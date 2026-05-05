import pandas as pd

############
#sector = 'land'
sector = 'energy'
#sector = 'water'
############
 
sce1 = 'BAU_RAC'
sce2 = 'KIG'
sce4 = 'ACC'
sce5 = 'FOS'

data_output1 = './2_Model/'+sce1+'/data_'+sector+'_'+sce1+ '_Output.csv'
data_output2 = './2_Model/'+sce2+'/data_'+sector+'_'+sce2+ '_Output.csv'
data_output4 = './2_Model/'+sce4+'/data_'+sector+'_'+sce4+ '_Output.csv'
data_output5 = './2_Model/'+sce5+'/data_'+sector+'_'+sce5+ '_Output.csv'

df1 = pd.read_csv(data_output1)
df2 = pd.read_csv(data_output2)
df4 = pd.read_csv(data_output4)
df5 = pd.read_csv(data_output5)

df_final = pd.concat([df1, df2, df4, df5], ignore_index=True)

df_final.to_csv( './2_Model/data_'+sector+'_output.csv', index = None, header=True)