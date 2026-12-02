"""Inherit exact NR2 training fields; open inner post only after global seal."""
from copy import deepcopy
from eval.proxytracer_ptt_q4_f1.reader import Q4F1Reader as HistoricalReader
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT, OUT, POLICY, read_ref
from .scheduler import MODEL_SCHEMA, MODEL_KEYS


class FullReader(HistoricalReader):
    def _validation_authorized(self):
        c.require(POLICY['production_authorized'] and POLICY['validation_numeric_authorized'], 'full validation permission')
        c.require(self._validation_ref is not None and read_ref(self._validation_ref) == self._validation_record,
            'unchanged complete full NR2 model barrier')

    def set_validation_seal(self, reference):
        c.require((ROOT/reference['path']).absolute().is_relative_to(OUT), 'own full NR2 model seal')
        value = read_ref(reference)
        c.require(value['passed'] and value['schema'] == MODEL_SCHEMA and set(value['models']) == MODEL_KEYS,
            'all six production B models required')
        from .fit import verify_endpoint, POOLING_POLICY, READOUT
        for key, ref in value['models'].items():
            complete = verify_endpoint(ref, purpose='production', guard=self.clock.guard)
            context = complete['identity_context']; method, inner = key.split('-i')
            c.require(context['arm'] == {'JS': 'Full-SUP', 'JP': 'Full-P'}[method] and
                context['inner_repeat'] == int(inner) and context['model'] == READOUT and
                context['pooling_policy'] == POOLING_POLICY, 'exact method/role/pooling seal identity')
        if self._validation_ref is not None: c.require(self._validation_ref == reference, 'immutable model barrier')
        self._validation_ref = deepcopy(reference); self._validation_record = value
        return reference


VisitReader = FullReader
