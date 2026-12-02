"""Scientific choices fixed before reading new field values or fitting models."""
from . import common as c

EXPERT_FIELDS = {
 'ip': ('ip.version','ip.hdr_len','ip.len','ip.flags','ip.frag_offset','ip.proto'),
 'tcp_core': ('tcp.len','tcp.hdr_len','tcp.flags','tcp.window_size_value','tcp.urgent_pointer'),
 'tcp_options': ('tcp.options.mss_val','tcp.options.wscale.shift','tcp.options.sack_perm'),
 'tls_record': ('tls.record.content_type','tls.record.version','tls.record.length'),
 'tls_handshake': ('tls.handshake.type','tls.handshake.length','tls.handshake.version',
 'tls.handshake.session_id_length','tls.handshake.cipher_suites_length','tls.handshake.ciphersuite',
 'tls.handshake.comp_methods_length','tls.handshake.comp_method','tls.handshake.extensions_length',
 'tls.handshake.extension.type','tls.handshake.sig_hash_alg_len','tls.handshake.sig_hash_alg'),
}
FIELDS = tuple(f for group in EXPERT_FIELDS.values() for f in group)
ENUMS = {'ip.version':(4,6), 'ip.flags':tuple(range(8)), 'ip.proto':(6,17),
         'tcp.flags':tuple(range(512)), 'tcp.options.sack_perm':(0,1),
         'tls.record.content_type':(20,21,22,23,24),
         'tls.record.version':tuple(range(0x300,0x305)),
         'tls.handshake.version':tuple(range(0x300,0x305)),
         'tls.handshake.type':tuple(range(256)), 'tls.handshake.comp_method':tuple(range(256))}


def definition():
    return dict(experiment='ProxyTracer-PTT-F1', schema='PTT-Full-IDFree-v2',
        upstream_revision=c.REVISION, fields=list(FIELDS), expert_fields=EXPERT_FIELDS,
        observation='TCP+UDP in frozen visit window and authenticated carrier union; UDP IP-only',
        prior_tcp_contract='outputs/proxytracer-ptt-full/run-01/p0/experiment-contract.json',
        input_revision_user_confirmed=True,udp_new_experts=0,udp_tcp_tls_fields='absent; natural expert mask false',
        packet_budget=512, sampling='connection endpoints + sqrt largest remainder + ordinal-uniform',
        tls_multiple='first wire-order complete record/handshake per completion packet; first list item',
        preprocessing='post-training-only numeric log1p standardization; fixed enums or post-only vocabulary',
        public_enums=ENUMS, hidden_dim=128, heads=4, dropout=.3, use_flow_features=False,
        sparse_dispatch='grouped', presence_mask=True, sigmoid_gate_renormalize=False,
        singleton_bn='0 skipped; 1 running stats without update; >=2 original training BN',
        pooling='packet mean within connection, then equal connection mean within parent',
        arms=c.ARMS, pre_arms=sorted(c.PAIRED), projection=[128,128,64], residual_predictor=[64,128,64],
        ssl_temperature=.2, observed_field_mask_probability=.15, natural_presence_unchanged=True,
        ssl_mask_semantics='explicit_token after field embedding/alignment',
        stage_a_epochs=100, stage_b_epochs=[20,50,100], supervised_epochs=[40,100,200],
        recipes=[dict(id='U1-rate',lr_a=.001,lr_b=.0005,weight_decay=.0001),
                 dict(id='Conservative-rate',lr_a=.0003,lr_b=.00015,weight_decay=.0001)],
        selection_seed=20261112, final_seeds=[20261113,20261114,20261115],
        optimizer='AdamW', clip_gradient_norm=5., external_test_pre=False,
        scientific_outer_roles=40, inner_pipelines=1440, final_pipelines=720,
        bootstrap=dict(replicates=20000,seed=2026111201,unadjusted_level=.95,
                       family_level=.9875,method='paired percentile / four-comparison Bonferroni'),
        tolerances=dict(parameters_atol=1e-4,parameters_rtol=1e-4,logits_atol=1e-4,logits_rtol=1e-4,
                        gradient_atol=1e-4,gradient_rtol=1e-4),
        engineering_budget_seconds=c.CAP,closeout_seconds=c.RESERVE,
        complete_experiment_budget='pending measured engineering closeout and user decision')
