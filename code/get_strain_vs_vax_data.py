import os
import csv
import subprocess
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime
import matplotlib.dates as mdates


def get_parent_directory():
    """
    @func: get_parent_directory()
    @desc: function to find and return the parent directory of the current file
    @params: NaN
    @return: parent_dir --> location of the current parent directory
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    return parent_dir

# sets working directory as the parent folder
os.chdir(get_parent_directory())


class Clean_NCBI_Influenza_Data():
    """
    @class: Clean_NCBI_Influenza_Data()
    @desc: extract, retreive, and modify the NCBI Influenza Database produced table to fit the needs of the project
    @params: NaN
    @return: NaN
    """
    def __init__(self):
        self.columns = ['Accession', 'Length', 'Host', 'Protein', 'Subtype', 'Country', 'Region', 'Date', \
                        'Virus name', 'Mutations', 'Age', 'Gender', 'Lineage', 'VacStr', 'Complete'] 
        self.column_types = {'Accession': str, 'Length': str, 'Host': str, 'Protein': str, 'Subtype': str, 'Country': str, 'Region': str, 'Date': str, \
                              'Virus name': str, 'Mutations': str, 'Age': str, 'Gender': str, 'Lineage': str, 'VacStr': str, 'Complete': str} 
        
    @classmethod
    def extract_all_tables(self):
        """
        @func: extract_all_tables()
        @desc: reads the web file from the NCBI influenza database with selected query, finds the desired data table, extracts its data, and writes it to csv
        @params: ncbi_influenza_database.html --> the html file to extract from
        @return: ncbi_influenza_data.csv --> the output csv file with the extracted data
        """
        CLD = Clean_NCBI_Influenza_Data()
        ##--- retreive the NCBI Influenza Database html file with specified query
        html_file = r'P6_T2/ncbi_influenza_database.html'                                                              # define html file name to extract tables from
        result = subprocess.run(['bash', r'P6_T2/get_ncbi_influenza_database.sh'], capture_output = True, text = True) # run CURL on bash script to get hmtl
        if result.returncode != 0:
            print("Error Scraping File: ")
            print(result.stderr)
        else:
            print("File Retrieved Successfully") 
        ##--- reads the html file
        with open(html_file, 'r') as file:
            html_content = file.read()
        ##--- parses through the html and to uncover all tables
        soup = BeautifulSoup(html_content, 'html.parser')
        tables = soup.find_all('table')
        ##--- selects the desired table and writes its data to csv
        for table in tables:
            if CLD.pick_table(html_table = table) == True:                                             # select desired table
                table_data = CLD.extract_table_data(html_table = table)                                # extract table data
                CLD.write_to_csv(table_data = table_data, filename = r'P6_T2/ncbi_influenza_data.csv') # write data to csv

    def pick_table(self, html_table):
        """
        @func: pick_table()
        @desc: helper method used to aid in selecting the desired table to be extracted in extract_all_tables()
        @params: html_table --> a table found inside the html file being extracted in extract_all_tables()
        @return: the column names of the inputted table
        """
        if html_table:
            header_row = html_table.find('tr')                                     # find header row
            if header_row:
                header_cols = header_row.find_all(['th'])                          # find header columns
                header_names = [col.get_text(strip = True) for col in header_cols] # get header column names
                return all(col_name in header_names for col_name in self.columns)  # return header column names
        return False

    def extract_table_data(self, html_table):
        """
        @func: extract_table_data()
        @desc: helper method for extract_all_tables() tasked with extracting inputted table data and storing it temporarily
        @params: html_table --> the desired html table for extracting data from
        @return: table_data --> the stored html table data
        """
        table_data = []                                                 # establish method for storing data
        if html_table:
            rows = html_table.find_all('tr')                            # locate every row in the table
            for row in rows:
                cols = row.find_all(['td', 'th'])                       # locate every column in every row
                row_data = [col.get_text(strip = True) for col in cols] # get data for every row
                table_data.append(row_data)                             # add data to storage
        return table_data                                               # return stored data

    def write_to_csv(self, table_data, filename):
        """
        @func: write_to_csv()
        @desc: helper method for extract_all_tables() designed to take stored table data and convert it to a csv file
        @params: table_data --> table data stored as a list type
                   filename --> the file name to be used for the completed csv output
        @return: a csv file containing the provided table with the provided file name
        """
        with open(filename, 'a', newline = '') as csvfile:
            writer = csv.writer(csvfile) # create new csv file
            writer.writerows(table_data) # transfer input data to csv file
            
    @classmethod
    def process_raw_data(self):
        """
        @func: process_raw_data()
        @desc: supervising class method for processing modifications the the raw dataset
        @params: NaN
        @return: a modified csv file of the raw dataset
        """
        CLD = Clean_NCBI_Influenza_Data()
        ##--- specifies the values to assist the method's operations
        output_data = r'P6_T2/influenza_data.csv' # csv file produced by extract_all_tables()
        raw_data = r'P6_T2/ncbi_influenza_data'   # the filename to write the modified csv to
        state = 'Washington'                      # the state to filter the raw dataset with
        ##--- perform transformations on the raw data
        filtered_df = CLD.filter_raw_data(state = state, data = raw_data) # filter the raw data down to only entries with 'state'
        cleaned_df = CLD.clean_raw_data(filtered_data = filtered_df)      # add, remove, and rename columns
        converted_df = CLD.convert_raw_data(cleaned_data = cleaned_df)    # convert columns to new data types if needed
        ##--- export transformed data to output csv
        output_df = converted_df 
        output_df.reset_index(drop = True, inplace = True) # reset row index
        output_df.to_csv(output_data, index = False)       # convert data frame to output csv
        print("\n", output_df, "\n")
            
    def filter_raw_data(self, state, data):
        """
        @func: filter_raw_data()
        @desc: remove all rows not centralized to a specified state
        @params: state --> rows to keep have this state
                  data --> raw csv data extracted by the extract_all_tables() method
        @return: filtered_df --> dataframe containing the kept rows
        """
        raw_df = pd.read_csv(data, dtype = self.column_types)
        filtered_df = raw_df[raw_df['Virus name'].str.contains(state)] # remove all rows that don't contain the specified 'state'
        return filtered_df                                             # return filtered data frame
        
    def clean_raw_data(self, filtered_data):
        """
        @func: clean_raw_data()
        @desc: mod the columns and data
        @params: filtered_df --> dataframe produced by filter_raw_data()
        @return: cleaned_df --> adjusted dataframe after data cleaning operations
        """
        cleaned_df = pd.DataFrame(filtered_data)
        ##--- drops unecessary columns from the raw data
        cleaned_df.dropna(axis = 1, how = 'all', inplace = True)                                    # remove columns with no entries
        cleaned_df.drop(columns = ['Host', 'Country', 'Region'], inplace = True, errors = 'ignore') # remove columns with 1 exclusive entry
        ##--- splits the ['Virus name'] column into multiple columns to separate the information contained within it
        virus_name_split = cleaned_df['Virus name'].str.split('/', expand = True, n = 3)                                 # split 'Virus name' into multiple columns
        cleaned_df[['Virus Name-Type', 'Virus Name-State', 'Virus Name-Unknown1', 'Virus Name-Year']] = virus_name_split # define names for the split columns
        cleaned_df['Type'] = cleaned_df['Virus Name-Type'].str.split().str[-1].str.strip('(')                            # assign type from 'Virus name' to new column
        cleaned_df['State'] = cleaned_df['Virus Name-State'].str.strip()                                                 # assign state from 'Virus name' to new column
        cleaned_df['Unknown1'] = cleaned_df['Virus Name-Unknown1'].str.strip()                                           # assign collector~id combo from 'Virus name' to new column
        cleaned_df['Collection Date'] = cleaned_df['Virus Name-Year'].str.strip(')')                                     # assign date from 'Virus name' to new column
        ##--- removes rows from the data where the string "mouse" appeared
        cleaned_df = cleaned_df[~cleaned_df.apply(lambda row: row.astype(str).str.contains('mouse').any(), axis = 1)]
        ##--- splits the combined data contained in ['Unknown1'] into 2 columns containing the information from ['Unknown1']
        split_unknown1 = cleaned_df['Unknown1'].str.split('-', n = 1, expand = True) # split 'Unknown1' column into 2 columns
        cleaned_df['Collector'] = split_unknown1[0]                                  # collector contains the collector/researcher/institute
        cleaned_df['Collection ID'] = split_unknown1[1]                              # collection id contains the collector given ID to the virus
        for index, row in cleaned_df.iterrows():
            if pd.isna(row['Collection ID']) and not pd.isna(row['Collector']):      # ensure id resides in 'CollectionID' if/when 'Collector' is None
                cleaned_df.at[index, 'Collection ID'] = row['Collector']
                cleaned_df.at[index, 'Collector'] = None
        ##--- changes the column names of specific columns
        cleaned_df['Strain Variant'] = cleaned_df['Lineage']
        cleaned_df['Vaccine Strain'] = cleaned_df['VacStr']
        cleaned_df['Mutation'] = cleaned_df['Mutations']
        cleaned_df['Strain Length'] = cleaned_df['Length']
        ##--- drop all columns that have become uneccessary or obsolete after the previous modifications have been enacted
        cleaned_df.drop(columns = ['Virus Name-Type', 'Virus Name-State', 'Virus Name-Unknown1', 'Virus Name-Year', 'Virus name', 'State', \
                                   'Unknown1', 'Lineage', 'VacStr', 'Mutations', 'Length'], inplace = True, errors = 'ignore')
        return cleaned_df # return the cleaned data frame
    
    def convert_raw_data(self, cleaned_data):
        """
        @func: convert_raw_data()
        @desc: transform column values to different types and displays
        @params: cleaned_data --> the dataframe modified by clean_raw_data()
        @return: converted_df --> dataframe containing the transformed values
        """
        converted_df = pd.DataFrame(cleaned_data)
        ##--- changes the 'Date' column to new datetime column
        converted_df['Release Date'] = pd.to_datetime(converted_df['Date'])              # convert column to datetime
        converted_df['Release Date'] = converted_df['Release Date'].map(mdates.date2num) # converts column datetime values to epoch timestamps
        converted_df['Release Date'] = converted_df['Release Date'].map(mdates.num2date) # converts column epoch timestamp values to iso timestamp values
        ##--- drops obsolete columns and reorganizes kept columns
        converted_df.drop(columns = ['Date'], inplace = True, errors = 'ignore') # remove 'Date' column
        converted_df = converted_df[['Accession', 'Strain Length', 'Protein', 'Type', 'Subtype', 'Mutation', 'Strain Variant', 'Vaccine Strain', 'Complete', \
                                     'Collector', 'Collection ID', 'Collection Date', 'Release Date']]
        return converted_df # return the data frame modified with conversions
    

if __name__ == '__main__':
    # Clean_NCBI_Influenza_Data().extract_all_tables() # extract the data
    Clean_NCBI_Influenza_Data().process_raw_data()     # mod the data
    
