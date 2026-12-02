"""Header-state recognition of confirmed TCP zero-window control probes.

No SID, byte-value test, fixed timeout, TLS signature or classifier feedback is
used.  A candidate is withheld only provisionally; an incompatible reply or an
unconfirmed capture suffix replays its original bytes through the old parser.
"""
from collections import Counter


POLICY = 'zero_window_probe_v1'
_MASK = 0xffffffff


def _distance(value, origin):
    return ((int(value)-int(origin)+(1 << 31)) & _MASK)-(1 << 31)


class ZeroWindowProbeObserver:
    """One instance per independently reconstructed bidirectional TCP epoch."""

    def __init__(self):
        self.origins = {}
        self.epoch_valid = True
        self.last_peer_advertisement = {}
        self.last_payload_end = {}
        self.pending = {1: [], -1: []}
        self.confirmed = []
        self.events = []
        self.counts = Counter()

    def _release(self, direction, reason):
        replay = []
        for item in self.pending[direction]:
            replay.append(item['packet'])
            self.counts['replayed_candidates'] += 1
            self.events.append(dict(operation='candidate_replayed', probe_ordinal=item['packet']['ordinal'],
                                    direction=direction, reason=reason))
        self.pending[direction] = []
        return replay

    def observe(self, *, direction, seq, ack, flags, window, payload, ordinal, timestamp_ns):
        if direction not in (-1, 1):
            raise ValueError('control observer requires one canonical signed direction')
        direction, seq, ack = int(direction), int(seq) & _MASK, int(ack) & _MASK
        flags, window = int(flags), int(window)
        packet = dict(direction=direction, seq=seq, payload=bytes(payload), ordinal=int(ordinal),
                      timestamp_ns=int(timestamp_ns), syn=bool(flags & 2))
        replay = []
        if flags & 2:
            origin = (seq+1) & _MASK
            if direction in self.origins and self.origins[direction] != origin:
                self.epoch_valid = False
            self.origins[direction] = origin

        # A later peer ACK/window is independent corroboration.  Do not label a
        # lone, conflicting byte a probe merely because it would otherwise fail.
        if flags & 16:
            pending_direction = -direction
            candidates = self.pending[pending_direction]
            if candidates:
                expected = candidates[0]['ack']
                if ack == expected and window == 0 and not flags & (1 | 2 | 4):
                    for item in candidates:
                        self.counts['confirmed_probes'] += 1
                        self.counts['excluded_application_stream_bytes'] += 1
                        event = dict(operation='zero_window_probe_confirmed',
                            direction=pending_direction, prior_ACK_ordinal=item['prior_ACK_ordinal'],
                            preceding_payload_ordinal=item['preceding_payload_ordinal'],
                            probe_ordinal=item['packet']['ordinal'], confirming_ACK_ordinal=int(ordinal),
                            sender_relative_offset=_distance(item['ack'], self.origins[pending_direction]),
                            peer_advertised_window=0, probe_payload_bytes=1,
                            payload_value_used_for_qualification=False)
                        self.events.append(event)
                        self.confirmed.append(dict(direction=pending_direction, ack=item['ack'],
                                                   probe_ordinal=item['packet']['ordinal'], resumed=False))
                    self.pending[pending_direction] = []
                else:
                    replay.extend(self._release(pending_direction, 'peer_ACK_or_window_does_not_confirm'))
            self.last_peer_advertisement[-direction] = dict(ack=ack, window=window, ordinal=int(ordinal))

        if flags & (1 | 4):
            for source_direction in (1, -1):
                replay.extend(self._release(source_direction, 'connection_close_before_confirmation'))

        peer = self.last_peer_advertisement.get(direction)
        tail = self.last_payload_end.get(direction)
        within_epoch = (self.epoch_valid and len(self.origins) == 2 and
                        direction in self.origins and
                        0 < _distance(peer['ack'], self.origins[direction]) < (1 << 31)) if peer else False
        candidate = bool(within_epoch and flags == 16 and len(payload) == 1 and peer['window'] == 0
                         and tail and tail['end'] == peer['ack'] and ((seq+1) & _MASK) == peer['ack'])
        if candidate:
            self.pending[direction].append(dict(packet=packet, ack=peer['ack'],
                prior_ACK_ordinal=peer['ordinal'], preceding_payload_ordinal=tail['ordinal']))
            self.counts['probe_candidates'] += 1
            self.events.append(dict(operation='zero_window_probe_candidate', direction=direction,
                                    probe_ordinal=int(ordinal), prior_ACK_ordinal=peer['ordinal'],
                                    provisional=True))
        elif payload:
            start = (seq+int(bool(flags & 2))) & _MASK
            end = (start+len(payload)) & _MASK
            if tail is None or _distance(end, tail['end']) > 0:
                self.last_payload_end[direction] = dict(end=end, ordinal=int(ordinal))
            for confirmed in self.confirmed:
                if not confirmed['resumed'] and confirmed['direction'] == direction and start == confirmed['ack']:
                    confirmed['resumed'] = True
                    self.counts['confirmed_probes_with_resumption'] += 1
                    self.events.append(dict(operation='post_probe_data_resumption', direction=direction,
                                            probe_ordinal=confirmed['probe_ordinal'],
                                            resumption_ordinal=int(ordinal), payload_bytes=len(payload)))
        return dict(feed_current=not candidate, replay=replay)

    def finish(self):
        replay = []
        for direction in (1, -1):
            replay.extend(self._release(direction, 'capture_end_without_confirming_peer_ACK'))
        return replay

    def audit(self):
        return dict(policy=POLICY, counts=dict(self.counts), events=list(self.events),
                    pending_candidates=sum(map(len, self.pending.values())),
                    payload_persisted=False, changes_to_packet_fields_or_W=0)
