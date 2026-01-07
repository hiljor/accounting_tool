import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import json

from pathlib import Path

# Set up authentication for Google Sheets
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name('key.json', scope)
client = gspread.authorize(creds)

input_folder = Path("input")
# find csv file in recent_csv_folder
CSV_FILE = list(input_folder.glob("*.csv"))[0]

SETTINGS = json.load(open('settings.json'))
self_account = SETTINGS['self_account']
YEAR = SETTINGS['year']

sheet = client.open(f"Budsjett og resultatregnskap {YEAR} Kalliope").sheet1

bank_file = CSV_FILE
csv_data = pd.read_csv(bank_file, sep=';', encoding='utf8')

# Find first empty row in sheet, assuming an empty row is one where column B is empty
B_len = len(sheet.col_values(2))
write_row = B_len + 1

def format_date(date):
    date = date.split('.')
    date = '/'.join(date)
    return date

# Samle oppdateringer i en batch
cell_updates = []

# Iterer over dataene i motsatt rekkefølge
for index, row in csv_data.iloc[::-1].iterrows():
    cell_updates.append({
        'range': f'B{write_row}',  # Kolonne B (2)
        'values': [[format_date(row['Bokført'])]]
    })
    melding = "" 
    # If no sender name, use description
    if pd.isna(row['Debitornavn']) or row['Debitornavn'] == "":
        melding = str(row['Beskrivelse'])
    else:
        if row['Debitornavn'] == "Studinekoret Kalliope":
            if pd.notna(row['Melding']) and row['Melding'] != "":
                melding = str(row['Melding'])
            else:
                melding = "Til " + row["Kreditornavn"]
        else:
            melding = str(row['Debitornavn'])
            if pd.notna(row['Melding']) and row['Melding'] != "":
                melding += ": " + str(row['Melding'])
            else:
                melding += ": " + str(row['Beskrivelse'])
                
    cell_updates.append({
        'range': f'C{write_row}',  # Kolonne C (3)
        'values': [[melding]]
    })
    
    amount_str = row['Beløp (NOK)'].replace(',', '.')
    amount = abs(float(amount_str))
    
    if row['Fra konto'] != self_account:  # bank inn
        cell_updates.append({
            'range': f'D{write_row}',  # Kolonne D (4)
            'values': [[amount]]
        })
    else:  # bank ut
        cell_updates.append({
            'range': f'E{write_row}',  # Kolonne E (5)
            'values': [[amount]]
        })
    write_row += 1

# Bruk batch_update for å oppdatere alle cellene samtidig
sheet.batch_update(cell_updates)

print('Data written to Google Sheets')