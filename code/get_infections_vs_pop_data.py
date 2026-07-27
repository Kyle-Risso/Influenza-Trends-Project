##--- import the necessary modules
import os
import pandas as pd
from datetime import datetime
import matplotlib.dates as mdates

##--- set the working directory as the parent folder
def get_parent_directory():
    """
    @func: get parent directory
    @desc: finds and returns the parent directory of the script
    @params: NaN
    @return: parent_dir --> path of the parent directory
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    return parent_dir
    

class Create_OHLC_Table():
    def __init__(self):
        self.open_data = pd.read_csv(r'data/infections_by_open.csv')   # read open data
        self.close_data = pd.read_csv(r'data/infections_vs_close.csv') # read close data
    
    def separate_data(self):
        open_table = pd.DataFrame(self.open_data)   # open the open data
        close_table = pd.DataFrame(self.close_data) # open the close data
        tables = {}                            # define dict to hold dataframes for unique counties
        ##--- build data
        for county in open_table['county'].unique():
            open_table_county = open_table[open_table['county'] == county]                      # assign county col to var |
            close_table_county = close_table[close_table['county'] == county]                   # <------------------------|
            merged_df = pd.concat([open_table_county, close_table_county], ignore_index = True) # join open and close tables
            merged_df['open_date'] = pd.to_datetime(merged_df['open_date'])                     # confirm date cols are datetime vals |
            merged_df['close_date'] = pd.to_datetime(merged_df['close_date'])                   # <-----------------------------------|
            ##--- repair data
            missing_open = merged_df['open_date'].isnull() & merged_df['close_date'].notnull()                              # identify missing open dates
            missing_close = merged_df['close_date'].isnull() & merged_df['open_date'].notnull()                             # identify missing close dates
            merged_df.loc[missing_open, 'open_date'] = merged_df.loc[missing_open, 'close_date'] - pd.Timedelta(days = 6)   # fill in null open dates
            merged_df.loc[missing_close, 'close_date'] = merged_df.loc[missing_close, 'open_date'] + pd.Timedelta(days = 6) # fill in null close dates
            merged_df = merged_df.sort_values(by = 'open_date')                                                             # sort vals in order by date
            merged_df.reset_index(drop = True, inplace = True)                                                              # reset table index
            ##--- collapse identical rows
            merged_df = merged_df.drop_duplicates(subset = ['open_date', 'close_date', 'county', 'est_infections'], keep = 'first')
            ##--- assign open values
            merged_df['open_value'] = (merged_df['est_infections'].shift(1)).round(0)
            tables[county] = merged_df[['iid', 'open_date', 'close_date', 'county', 'pop', 'open_value', 'est_infections']]                 # reorganize cols   
        return tables
        
    @classmethod
    def create_OHLC_table(self):
        create_ohlc_table = Create_OHLC_Table()
        tables = create_ohlc_table.separate_data()
        all_table = tables.get('All')
        all_table = all_table.fillna(0)
        all_table.reset_index(drop = True, inplace = True)
        all_table['open_value'] = (all_table['open_value']).astype(int)
        all_table['high_value'] = (all_table['open_value'] + (all_table['est_infections'] / 100))
        all_table['low_value'] = (all_table['open_value'] - (all_table['est_infections'] / 100))
        ohlc_table = pd.DataFrame(columns = ['Date', 'Open', 'High', 'Low', 'Close', 'Tick Volume', 'Volume', 'Spread'])
        ohlc_table['Date'] = (all_table['open_date'])
        ohlc_table['Open'] = (all_table['open_value'] / all_table['pop'])
        ohlc_table['High'] = (all_table['high_value'] / all_table['pop'])
        ohlc_table['Low'] = (all_table['low_value'] / all_table['pop'])
        ohlc_table['Close'] = (all_table['est_infections'] / all_table['pop'])
        ohlc_table['Tick Volume'] = ((all_table['open_value'] + all_table['high_value'] + all_table['low_value'] + all_table['est_infections']) / 4).astype(int)
        ohlc_table['Volume'] = ((all_table['open_value'] + all_table['high_value'] + all_table['low_value'] + all_table['est_infections']) / 4).astype(int)
        ohlc_table['Spread'] = 0
        return ohlc_table
        
        
##--- execute the script in sequence
if __name__ == '__main__':
    ##--- set directory
    os.chdir(get_parent_directory())
    ##--- create data table
    ohlc_table = pd.DataFrame()
    create_ohlc_table = Create_OHLC_Table()
    ohlc_table = create_ohlc_table.create_OHLC_table()
    ##--- output data table
    print("\n", ohlc_table, "\n")
    ohlc_table.to_csv(r'data/infections_vs_pop.csv', index = False)
