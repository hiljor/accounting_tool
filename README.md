# Small organisation accounting scripts

This repository contains scripts to help with accounting tasks for a small organisation. It was created specifically to work with Studinekoret Kalliopes accounting needs, but can be adapted for other similar uses. You must fill in the necessary configuration details in the `settings.json` file before running the scripts.

Please refer to the individual script files for detailed usage instructions.

## Folder structure
- `input/`: Folder where input files (CSV bank statements and PDFs) should be placed.
- `output/`: Folder where output files will be saved.
  
## Files:
The scripts:
- `bilag.py`: Generates transaction overview PDFs from CSV data pulled from Sparebanken Norge bank statements.
- `update_sheet.py`: Updates Google Sheets with transaction data.

Other files:
- `settings.json`: Configuration file for the scripts. It should contain:
  - 'year': The fiscal year for which the scripts will process data.
  - 'self_account': The account number representing the organisation's own account.
  - 'sheet_name': The name of the Google Sheet to update.
- `requirements.txt`: List of required Python packages.
- `README.md`: This file.
- 

## Setup
1. Make sure you have Python 3.7 or higher installed.
2. Clone this repository to your local machine.
3. Set up google API credentials and add them to this folder as `key.json`.
4. Install the required Python packages from `requirements.txt`:
   ```
   pip install -r requirements.txt
   ```
5. Configure the `settings.json` file with the appropriate values.
   1. Create a file named `settings.json` in the same directory as the scripts.
   2. Add the following content, replacing the placeholder values with your actual settings:
   ```json
   {
       "year": 2023,
       "self_account": "12345678901",
       "sheet_name": "Your Google Sheet Name"
   }
   ```
6. Place the relevant CSV file and PDF files in the `input/` folder.
7. Run the scripts as needed.