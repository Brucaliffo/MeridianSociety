# Phase V step 7: final 4K renders of the improved slice (same five cameras as the baseline) plus macro details.
in_slice()
P,M=FOLDER+'/LS_SliceProd',FOLDER+'/LS_SliceMax'
MP,MM=FOLDER+'/LS_MacroProd',FOLDER+'/LS_MacroMax'
run_batch([(P,'A_Lumen',dict(temporal=8,cv='prod')),(M,'A_LumenMax',dict(temporal=16,cv='max',warm=96)),(M,'A_PT512',dict(spp=512)),(M,'A_PT1024',dict(spp=1024)),
           (MP,'X_Lumen',dict(temporal=8,cv='prod')),(MM,'X_LumenMax',dict(temporal=16,cv='max',warm=96)),(MM,'X_PT512',dict(spp=512))],'after')
'queued'
