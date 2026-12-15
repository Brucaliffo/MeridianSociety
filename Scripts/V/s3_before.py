# Phase V step 3: identical-camera baseline in four render configurations, 4K, before any slice changes.
in_slice()
P,M=FOLDER+'/LS_SliceProd',FOLDER+'/LS_SliceMax'
run_batch([(P,'B_Lumen',dict(temporal=8,cv='prod')),(M,'B_LumenMax',dict(temporal=16,cv='max',warm=96)),(M,'B_PT512',dict(spp=512)),(M,'B_PT1024',dict(spp=1024))],'before')
'queued'
