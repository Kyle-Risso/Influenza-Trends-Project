#!/bin/bash

# Updated URL after submitting the query
URL="https://www.ncbi.nlm.nih.gov//genomes/FLU/Database/nph-select.cgi?cmd=show_builder&country=USA&defline_saved=%3E%7Baccession%7D%20%7Bstrain%7D%20%7Byear%7D/%7Bmonth%7D/%7Bday%7D%20%7Bsegname%7D&download-select=fP&fday=01&fmonth=01&fpday=01&fpmonth=01&fpyear=2023&fyear=2019&go=database&host=Human&lab=exclude&lineage=include&niaid=include&query_1_count=61078&query_1_count_genome_sets=0&query_1_country=USA&query_1_fday=01&query_1_fmonth=01&query_1_fpday=01&query_1_fpmonth=01&query_1_fpyear=2023&query_1_fyear=2019&query_1_host=Human&query_1_lab=exclude&query_1_line=on&query_1_line_num=1&query_1_lineage=include&query_1_niaid=include&query_1_query_key=1&query_1_searchin=strain&query_1_segment=any&query_1_sequence=P&query_1_subtype_h=any&query_1_subtype_mix=include&query_1_subtype_n=any&query_1_swine=include&query_1_type=a&query_1_vac_strain=include&searchin=strain&segment=any&sequence=P&subtype_h=any&subtype_mix=include&subtype_n=any&swine=include&type=a&vac_strain=include"

# Output file for storing the HTML content
HTML_OUTPUT_FILE="ncbi_influenza_database.html"

# Use curl with -k to bypass SSL certificate verification and fetch the HTML content
curl -k -o "$HTML_OUTPUT_FILE" "$URL"