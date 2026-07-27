##--- import the necessary modules
import os
import hashlib
import math
import pandas as pd
import numpy as np
from datetime import datetime
import matplotlib.dates as mdates
from scipy.signal import savgol_filter

##--- set the working directory as the parent folder
def get_parent_directory():
    """
    @func: get_parent_directory()
    @desc: finds and returns the parent directory of the script
    @params: NaN
    @return: parent_dir --> path of the parent directory
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    return parent_dir

##--- convert generic date and/or time columns from data tables into iso timestamps
def convert_iso(table):
    """
    @func: convert iso [close_date]
    @desc: converts generic date/time values in data table columns to ISO timestamps
    @params: table --> the data table containing the generic date/time column to be converted (column == 'close_date')
    @return: table['close_date'] --> the data table column containing the converted ISO timestamp values
    """
    table = pd.DataFrame(table)
    ##--- translate date column to full iso
    table['close_date'] = pd.to_datetime(table['close_date'])      # table column to datetime
    table['close_date'] = table['close_date'].map(mdates.date2num) # datetime to epoch
    table['close_date'] = table['close_date'].map(mdates.num2date) # epoch to iso
    return table['close_date']

##--- convert generic date and/or time columns from data tables into iso timestamps
def convert_iso_opens(table):
    """
    @func: convert iso [open_date]
    @desc: converts generic date/time values in data table columns to ISO timestamps
    @params: table --> the data table containing the generic date/time column to be converted (column == 'open_date')
    @return: table['open_date'] --> the data table column containing the converted ISO timestamp values
    """
    table = pd.DataFrame(table)
    ##--- translate date column to full iso
    table['open_date'] = pd.to_datetime(table['open_date'])      # table column to datetime
    table['open_date'] = table['open_date'].map(mdates.date2num) # datetime to epoch
    table['open_date'] = table['open_date'].map(mdates.num2date) # epoch to iso
    return table['open_date']

def calculate_efficacy_rate(table):
    """
    @func: calculate efficacy rate
    @desc: calculates a vaccine's reliability
    @params: table --> the data table containing data on the number of vaccinated, unvaccinated, unweighted vaccinated infections, and unweighted unvaccinated infections
    @return: table['efficacy_rate'] --> vaccine effectiveness as a percentage
    """
    table = pd.DataFrame(table)
    table['vax_infection_rate'] = table['vax_infected'] / table['num_vax']                             # get infection rate of vaccinated
    table['unvax_infection_rate'] = table['unvax_infected'] / table['num_unvax']                       # get infection rate of unvaccinated
    table['efficacy_rate'] = (1 - (table['vax_infection_rate'] / table['unvax_infection_rate'])) * 100 # calculate vaccine efficacy/efficiency rate
    return table['efficacy_rate']
    
def create_primary_key(table):
    """
    @func: create primary key
    @desc: creates a primary key column representing a unique hash value for a table
    @params: table --> the data table to create the primary key for
    @return: table['iid'] --> table primary key column with a unique hash for each row
    """
    table = pd.DataFrame(table)
    table['nonce'] = range(len(table))                                                                                          # add nonce
    table['row_data'] = table.apply(lambda x: ','.join(map(str, x)), axis = 1)                                                  # combine row
    table['iid'] = table.apply(lambda x: hashlib.sha256((str(x['row_data']) + str(x['nonce'])).encode()).hexdigest(), axis = 1) # add pk col
    return table['iid']

def fill_data(table, ema_length=13):
    ##--- create the data frames for storage
    extra_table = pd.DataFrame()
    fill_table = pd.DataFrame()
    combined_table = pd.DataFrame()
    
    ##--- filter through percent_admitted values by facility
    for facility in table['facility'].unique():
        if facility == 'Unassigned ACH Region':
            ##--- add "Unassigned ACH Region" facility to data
            for date in table['close_date'].unique():  # loop through each unique date
                statewide_data = table[(table['facility'] == 'Statewide') & (table['close_date'] == date)] # get data for "Statewide" facility and specific dates
                top9_data = table[(table['facility'] != 'Statewide') & (table['close_date'] == date)]      # get data for the 9 known counties and specific dates
                extra_data = statewide_data.copy()                                                         # create copy of table using "Unassigned ACH Region" facility
                extra_data['facility'] = 'Unassigned ACH Region'                                           # set facility to "Unassigned ACH Region"
                extra_data['county'] = 'Extra'
                ##--- calculate values for Unassigned ACH Region
                extra_data['admission_difference'] = (statewide_data['percent_admitted'].iloc[0] - top9_data['percent_admitted'].mean()) # subtract statewide from the top 9 mean
                extra_data['percent_admitted'] = (statewide_data['percent_admitted'].iloc[0] - extra_data['admission_difference'])       # subtract difference from statewide
                extra_table = pd.concat([extra_table, extra_data], ignore_index=True)                                                   # add filled table to input table
            extra_table = extra_table[(extra_table['facility'] != 'Unassigned ACH Region') | (extra_table['percent_admitted'] != 0)]    # drop leftover 0 values
            extra_table = extra_table.sort_values(by=['season', 'facility'])
            extra_table = extra_table.reset_index(drop=True)
        else:
            ##--- calculate EMA forward and backwards
            facility_data = table[table['facility'] == facility].copy()                                                               # filter data for the current facility
            facility_data['ema_forward'] = facility_data['percent_admitted'].ewm(span=ema_length, min_periods=1).mean()               # calculate forwards EMA
            facility_data['ema_backward'] = facility_data['percent_admitted'][::-1].ewm(span=ema_length, min_periods=1).mean()[::-1]  # calculate backwards EMA
            ##--- combine and enhance EMAs to cover full span of the data and fill in 0 values
            facility_data['ema_combined'] = np.where(facility_data['ema_forward'] != 0, facility_data['ema_forward'], facility_data['ema_backward'])
            facility_data['percent_admitted_filled'] = np.where(facility_data['percent_admitted'] == 0, facility_data['ema_combined'], facility_data['percent_admitted'])
            ##--- append filled data to output table
            fill_table = pd.concat([fill_table, facility_data], ignore_index=True) # append complete data to table
            fill_table.rename(columns = {'percent_admitted_filled': 'percent_admitted'})
            fill_table = fill_table.reset_index(drop = True)
    fill_table['percent_admitted'] = fill_table['percent_admitted_filled']
    combined_table = pd.concat([combined_table, fill_table, extra_table], ignore_index = True)  # Concatenate all tables
    combined_table = combined_table[['season', 'open_date', 'close_date', 'county', 'facility', 'Class', 'Demographic', 'percent_admitted']] # reogranize columns
    combined_table = combined_table.sort_values(by = ['season', 'facility'])
    combined_table = combined_table.reset_index(drop = True)
    return combined_table


##--- clean and produce the "infections" data table
class Create_Infections_Close_Table():
    def __init__(self):
        ##--- read the data
        self.hospitalizations_data = pd.read_csv(r'data/OriginalData.csv') # read hospitalizations data
        self.vaccinations_data = pd.read_csv(r'data/vax_vs_county.csv')                       # read vaccinations data
        self.admissions_data = pd.read_csv(r'data/hospitalizations_vs_county.csv')            # read admissions data
        ##--- map hospitalizations data locations to WA, USA counties
        self.hospital_county_map = {
            'Better Health Together': 'Spokane',
            'Cascade Pacific Action Alliance': 'Thurston',
            'Elevate Health': 'Pierce',
            'Greater Health Now': 'Benton',
            'Healthier Here': 'King',
            'North Sound': 'Snohomish',
            'Olympic Community of Health': 'Jefferson',
            'Southwest Washington': 'Clark',
            'Statewide': 'All',
            'Thriving Together NCW': 'Chelan',
            'Unassigned ACH Region': None
        }
        
    ##--- transform hospitalizations table
    def clean_hospitalizations_data(self):
        """
        @func: clean "hospitalizations" data
        @desc: modifies the hospitalizations data table to better align with project analyses
        @params: N/A
        @return: hospitalizations_table --> modded data table containing hospitalizations for influenza for various facilities located in WA, USA
        """
        hospitalizations_table = pd.DataFrame(self.hospitalizations_data)
        hospitalizations_table['Location'] = "Statewide"
        ##--- remove data
        # hospitalizations_table = hospitalizations_table.groupby(['Season', 'Week Start', 'Week End', 'Location'], as_index = False).sum() # collapse rows under 'Care Type' col
        # hospitalizations_table.drop(columns = ['Week', 'dtm_updated'], inplace = True)                                       # remove unecessary cols
        hospitalizations_table.dropna(inplace = True)                                                                                     # drop null entries
        ##--- rename columns
        hospitalizations_table = hospitalizations_table.rename(columns = {
            'Season': 'season',
            'Week Start': 'open_date',
            'Week End': 'close_date',
            'Location': 'facility',
            'Class': 'Class',
            'Demographic': 'Demographic',
            '1-Week Percent Flu': 'percent_admitted',
        })
        ##--- repair data
        hospitalizations_table['close_date'] = convert_iso(table = hospitalizations_table)                                  # date to iso timestamp
        hospitalizations_table['open_date'] = convert_iso_opens(table = hospitalizations_table)
        hospitalizations_table['county'] = hospitalizations_table['facility'].map(self.hospital_county_map)                 # column for county locations of hospitals
        hospitalizations_table['percent_admitted'] = (hospitalizations_table['percent_admitted']/100).astype(float)         # percentage to decimal
        hospitalizations_table = fill_data(hospitalizations_table)                                                  # fill in missing data
        ##--- add in the missing counties
        admissions_table = pd.DataFrame(self.admissions_data)
        expansion_table = pd.DataFrame()
        copy_data = hospitalizations_table[hospitalizations_table['facility'] == 'Unassigned ACH Region'].copy()
        expansion_table = pd.concat([expansion_table, copy_data])
        top9_counties = ['Benton', 'Chelan', 'Clark', 'Jefferson', 'King', 'Pierce', 'Snohomish', 'Spokane', 'Thurston', 'All']
        for county in admissions_table['county']:
            if county not in top9_counties:
                county_table = copy_data.copy()
                county_table['county'] = county
                expansion_table = pd.concat([expansion_table, county_table]) 
                expansion_table = expansion_table[expansion_table['county'] != 'Extra']
        hospitalizations_table = pd.concat([hospitalizations_table, expansion_table], ignore_index = True)
        return hospitalizations_table
    
    ##--- transform vaccinations table
    def clean_vaccinations_data(self):
        """
        @func: clean "vaccinations" data
        @desc: modifies the vaccinations data table to better align with project analyses
        @params: N/A
        @return: vaccinations_table --> modded data table containing vaccination rates for populations of every county in WA, USA
        """
        vaccinations_table = pd.DataFrame(self.vaccinations_data)
        ##--- remove data
        vaccinations_table.dropna(inplace = True)
        ##--- rename columns
        vaccinations_table = vaccinations_table.rename(columns = {
            'Season': 'season',
            'County': 'county'
        })
        ##--- repair data
        vaccinations_table['num_vax'] = vaccinations_table['People Vaccinated'].str.replace(',', '').astype(int)                          # remove commas |
        vaccinations_table['pop'] = vaccinations_table['Population'].str.replace(',', '').astype(int)                                     # <-------------|
        vaccinations_table['num_unvax'] = vaccinations_table['pop'].astype(int) - vaccinations_table['num_vax'].astype(int)               # calculate num_unvax
        vaccinations_table['percent_vax'] = vaccinations_table['Coverage %'].str.replace('%', '').astype(float)/100                       # percent to decimal
        vaccinations_table['vax_ratio'] = '1:' + ((vaccinations_table['num_unvax'] / vaccinations_table['num_vax']).round(4)).astype(str) # calculate vax:unvax ratio
        ##--- Add "Unassigned ACH Region" data
        extra_county_data = pd.DataFrame()  # Create an empty DataFrame for "Unassigned ACH Region" data
        for season in [-3, -2, -1, 0]:  # Loop through each season
            statewide_data = vaccinations_table[(vaccinations_table['county'] == 'All') & (vaccinations_table['season'] == season)]  # Get data for "All" county and specific season
            known_counties_data = vaccinations_table[(vaccinations_table['county'].isin(['Benton', 'Chelan', 'Clark', 'Jefferson', 'King', 'Pierce', 'Snohomish', 'Spokane', 'Thurston'])) & (vaccinations_table['season'] == season)]  # Get data for known counties and specific season
            extra_county_data_season = statewide_data.copy()  # Create a copy for "Unassigned ACH Region" data for the specific season
            extra_county_data_season['county'] = 'Extra'  # Assign county as "Extra"
            extra_county_data_season['pop'] = extra_county_data_season['pop'] - known_counties_data['pop'].sum()  # Subtract known counties' population from "All" to get "Extra" population for the specific season
            extra_county_data_season['num_vax'] = extra_county_data_season['num_vax'] - known_counties_data['num_vax'].sum()  # Subtract known counties' vaccinated from "All" to get "Extra" vaccinated for the specific season
            extra_county_data_season['num_unvax'] = extra_county_data_season['pop'] - extra_county_data_season['num_vax']  # Calculate unvaccinated for "Extra" for the specific season
            extra_county_data_season['percent_vax'] = extra_county_data_season['num_vax'] / extra_county_data_season['pop']  # Calculate percentage vaccinated for "Extra" for the specific season
            extra_county_data_season['vax_ratio'] = '1:' + (extra_county_data_season['num_unvax'] / extra_county_data_season['num_vax']).round(4).astype(str)  # Calculate vax:unvax ratio for "Extra" for the specific season
            extra_county_data = pd.concat([extra_county_data, extra_county_data_season], ignore_index=True)  # Concatenate data for all seasons
        ##--- Combine all data
        vaccinations_table = pd.concat([vaccinations_table, extra_county_data], ignore_index=True)
        vaccinations_table = vaccinations_table[['season', 'county', 'pop', 'num_vax', 'num_unvax', 'percent_vax', 'vax_ratio']]          # reorganize cols
        return vaccinations_table
    
    def clean_admissions_data(self):
        # Retrieve data and filter known counties
        admissions_table = pd.DataFrame(self.admissions_data)
        known_counties = ['Benton', 'Chelan', 'Clark', 'Jefferson', 'King', 'Thurston', 'Snohomish', 'Spokane', 'Pierce']
        known_counties_data = admissions_table[admissions_table['county'].isin(known_counties)]
        # Calculate mean admissions for known counties and statewide admissions
        known_admissions = known_counties_data['num_admissions_per_100000'].mean()
        all_admissions = admissions_table.loc[admissions_table['county'] == 'All', 'num_admissions_per_100000'].iloc[0]
        # Calculate "Extra" admissions and add to data
        admissions_difference = all_admissions - known_admissions
        extra_admissions = (all_admissions - admissions_difference).round(0)
        extra_admissions_data = pd.DataFrame({'county': ['Extra'], 'num_admissions_per_100000': [extra_admissions]})
        admissions_table = pd.concat([admissions_table, extra_admissions_data], ignore_index=True)
        ##--- calculate admissions for missing counties
        admissions_table_sorted = admissions_table.sort_values(by='num_admissions_per_100000', ascending=False)
        ma_length = 16
        admissions_table_sorted['EMA'] = (admissions_table_sorted['num_admissions_per_100000'].ewm(span=ma_length, adjust=False).mean()).round(0)
        admissions_table_sorted.loc[admissions_table_sorted['num_admissions_per_100000'] == 0, 'num_admissions_per_100000'] = admissions_table_sorted['EMA']
        admissions_table_sorted = admissions_table_sorted.sort_values(by='num_admissions_per_100000', ascending=False)
        admissions_table = admissions_table.sort_values(by='num_admissions_per_100000', ascending=False)
        admissions_table['num_admissions_per_100000'] = admissions_table_sorted['num_admissions_per_100000']
        return admissions_table
    
    ##--- produce the output table
    @classmethod
    def create_infections_close_table(self):
        """
        @func: create "infections" table
        @desc: classmethod retrieves the modded "hospitalizations" and "vaccinations" tables; joins tables to produce the "infections" data table
        @params: N/A
        @return: infections_close --> modded data table containing vaccination rates; hospital admissions rates for county; date in WA, USA
        """
        cit = Create_Infections_Close_Table()
        ##--- retrieve data
        hospitalizations_table = cit.clean_hospitalizations_data() # get the modded hospitalizations table
        vaccinations_table = cit.clean_vaccinations_data()         # get the modded vaccinations table
        ##--- join data
        infections_close = pd.DataFrame()
        infections_close = pd.merge(hospitalizations_table, vaccinations_table, on = ['season', 'county'], how = 'left') # join the hospitalizations & vaccinations data
        ##--- remove data
        infections_close.drop(columns = ['season'], inplace = True) # remove season col
        infections_close.dropna(inplace = True)                     # drop null values
        ##--- repair data
        infections_close['nonce'] = range(len(infections_close))                                                                                                        # add nonce
        infections_close['row_data'] = infections_close.apply(lambda x: ','.join(map(str, x)), axis = 1)                                                                # combine row
        infections_close['iid'] = create_primary_key(infections_close)                                                                                                  # add pk col
        infections_close = infections_close[['iid', 'open_date', 'close_date', 'county', 'pop', 'num_vax', 'num_unvax', 'percent_vax', 'vax_ratio', 'Class', 'Demographic', 'percent_admitted']] # organize cols
        return infections_close
    
    ##--- calculate total infections
    def get_total_infections(self, infections_close, admissions_table):
        ##--- retrieve data
        admissions_table = pd.DataFrame(self.admissions_data) # get the admisssions table
        ##--- join data
        infections_close = pd.merge(infections_close, admissions_table, on = ['county'], how = 'left') # join infections table with admissions data
        ##--- calculate flu hospitalizations
        infections_close['num_admissions'] = (((infections_close['num_admissions_per_100000'] * infections_close['pop']) / 100000) / 104) # get total hospitalizations
        infections_close['num_flu_admissions'] = (infections_close['percent_admitted'] * infections_close['num_admissions']).astype(int)  # get flu hospitalizations
        ##--- calculate flu vaccine efficacy rate
        infections_close['vax_infected'] = infections_close['num_vax'] * \
            (infections_close['num_flu_admissions'] / infections_close['num_admissions']) * infections_close['percent_vax']       # estimate unweighted vaccinated infections
        infections_close['unvax_infected'] = infections_close['num_unvax'] * \
            (infections_close['num_flu_admissions'] / infections_close['num_admissions']) * (1 - infections_close['percent_vax']) # estimate unweighted unvaccinated infections
        infections_close['efficacy_rate'] = calculate_efficacy_rate(table = infections_close)                                     # calculate the vaccine efficacy rates
        infections_close.dropna(subset = ['efficacy_rate'], inplace = True)                                                       # drop rows with null efficacy rates
        ##--- estimate number of infections
        infections_close['vax_infected'] = infections_close['vax_infected'] * (infections_close['efficacy_rate'] / 100)                     # get weighted vaccinated infections
        infections_close['unvax_infected'] = infections_close['unvax_infected'] * (infections_close['efficacy_rate'] / 100)                 # get weighted unvaccinated infections
        infections_close['est_infections'] = ((infections_close['vax_infected'] + infections_close['unvax_infected']).round(0)).astype(int) # estimate total infections
        ##--- repair data
        infections_close['pop'] = (infections_close['pop'].round(0)).astype(int)                                                                          # convert cols to int |
        infections_close['num_vax'] = (infections_close['num_vax'].round(0)).astype(int)                                                                  #                     |
        infections_close['num_unvax'] = (infections_close['num_unvax'].round(0)).astype(int)                                                              # <-------------------|
        infections_close['id'] = create_primary_key(infections_close)                                                                                    # update primary key
        infections_close = infections_close.drop_duplicates(subset = ['open_date', 'close_date', 'county', 'Class', 'Demographic', 'est_infections'], keep = 'first')
        infections_close = infections_close.rename(columns = {
            'id': 'Row ID',
            'open_date': 'Open',
            'close_date': 'Close',
            'Class': 'Class',
            'Demographic': 'Demographic',
            'est_infections': 'Infection Count'
        })
        infections_close = infections_close.sort_values(by = 'Demographic')
        infections_close.reset_index(drop = True, inplace = True)
        infections_close = infections_close[['Row ID', 'Open', 'Close', 'Class', 'Demographic', 'Infection Count']] # organize cols
        return infections_close


##--- execute the script in sequence
if __name__ == '__main__':
    ##--- set directory
    os.chdir(get_parent_directory())
    ##--- create data table
    infections_close = pd.DataFrame()
    cit = Create_Infections_Close_Table()
    infections_close = cit.create_infections_close_table() # get "infections" table
    admissions_table = cit.clean_admissions_data()
    ##--- build data table
    infections_close = cit.get_total_infections(infections_close, admissions_table) # estimate total infections
    ##--- output data table
    print("\n", infections_close, "\n")
    infections_close.to_csv(r'data/infections_vs_demographic.csv', index = False)
