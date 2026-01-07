# bilag.py
# Script to generate transaction overview PDFs from CSV data pulled from Sparebanken Norge bank statements.
# Remember to set the correct year and self_account in settings.json before running.
# File requirements: 
# - A CSV file in the 'csv/year/' folder.
# - A single payment confirmation PDF in the 'Betalinger/' folder which contains all payment pages.

# When the script is run, it generates transaction overview PDFs in landscape format
# for each month found in the CSV data and saves them in the 'Bilag/' folder. It also marks
# the payment confirmation PDFs with their corresponding voucher numbers.

from fpdf import FPDF
import pandas as pd
import os
from typing import List
from pathlib import Path
import pymupdf
import re
import json


INPUT_DIR = Path("input")
OUTPUT_DIR = Path("output")
# find file in folder
CSV_FILE = list(INPUT_DIR.glob("*.csv"))[0]
BILAG_START = 1

SETTINGS = json.load(open('settings.json'))
YEAR = SETTINGS['year']

class PDF(FPDF):
    def __init__(self, orientation="L", unit="mm", format="A4"):
        super().__init__(orientation, unit, format)
        self.title = ""
        # Add Unicode font
        # Default to core font fallback
        self.font_family = "Helvetica"
        self.font_style_regular = ""
        self.font_style_bold = "B"

    def header(self):
        self.set_font(self.font_family, self.font_style_regular, 12)
        self.cell(0, 0, self.title, align="C", ln=True)
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font(self.font_family, self.font_style_regular, 8)
        self.cell(0, 10, f"Side {self.page_no()}", align="C")


def load_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(path, sep=";", encoding="utf-8", decimal=",")


def prepare_data(df: pd.DataFrame, bilag_start_value: int) -> pd.DataFrame:
    
    # reverse rows
    df = df.iloc[::-1].copy()

    # remove last two columns
    df = df.iloc[:, :-2]

    # add Bilagsnr.
    df["Bilagsnr."] = range(bilag_start_value, bilag_start_value + len(df))

    # convert Rentedato to datetime and build 'm' (YYYY-MM)
    df["Rentedato"] = pd.to_datetime(df["Rentedato"], format="%d.%m.%Y")
    df["m"] = df["Rentedato"].dt.strftime("%Y-%m")

    # revert Rentedato to dd.mm.yyyy string
    df["Rentedato"] = df["Rentedato"].dt.strftime("%d.%m.%Y")
    
    add_ID_column(df)
    
    add_cross_column(df)

    return df

def add_cross_column(data: pd.DataFrame):
    """ add cross marking column to dataframe """
    # add cross match column
    data["Kryss"] = ""
    
    pdf_file = list(Path(INPUT_DIR).glob("*.pdf"))[0]
    pdf_file = pymupdf.open(os.path.join(INPUT_DIR, pdf_file.name))
    
    mapping_file = "bilag_page_mapping.json"
    # clear mapping file
    open(mapping_file, "w", encoding="utf-8").close()
    
    mapping = []
    
    for page in pdf_file:
        pdf_match_str = get_ID_from_page(page)
        for index, row in data.iterrows():
            match_found = False
            if ID_match(pdf_match_str, row["ID"]):
                data.at[index, "Kryss"] = "X"
                # save page number and bilagsnr
                mapping.append({
                    "page_number": page.number + 1,
                    "bilagsnr": int(row["Bilagsnr."])
                })
                match_found = True
                break
        if not match_found:
            print("Found no match for page", page.number + 1)
            
    # save mapping to file
    with open(mapping_file, "w", encoding="utf-8") as f:
        json.dump(mapping, f, indent=4)

def ID_match(page_ID, row_ID) -> int:
    """ check if two ID strings match """
    
    # page_ID and row_ID are strings with format: sender-receiver-amount-date
    # The page date is allowed to differ from the row date by one day (to account for processing delays)
    page_parts = page_ID.split('-')
    row_parts = row_ID.split('-')
    if len(page_parts) != 4 or len(row_parts) != 4:
        return False
    # compare sender, receiver, amount
    for i in range(3):
        if page_parts[i] != row_parts[i]:
            return False
        
    # compare date with one day tolerance
    page_date = pd.to_datetime(page_parts[3], format="%d.%m.%Y")
    
    row_date = pd.to_datetime(row_parts[3], format="%d.%m.%Y")
    date_diff = abs((page_date - row_date).days)
    if date_diff > 1:
        return False
    
    return True

def get_ID_from_page(page) -> str:
    """ extract unique identifier string from pdf page """
    text = page.get_text()
    page_id = []
    match = re.findall(r'(?<!\d)(\d{4}\s\d{2}\s\d{5})(?!\d)', text)
    page_id += match[0:2] if match else [''] # First two matches: Sender and Receiver
    match = re.search(r'NOK (.*,\d{2})', text) # Bokført beløp
    page_id += [match.group(1)] if match else ""
    match = re.search(r'(\d{2}\.\d{2}\.\d{4})', text)
    page_id += [match.group(1)] if match else ""
    page_id = '-'.join(page_id).replace(' ', '')
    return page_id


def add_ID_column(data: pd.DataFrame):
    """ add unique identifier column to dataframe """
    # add identifier column
    data["ID"] = data.index.astype(str)
    # fill column
    for index, row in data.iterrows():
        data.at[index, "ID"] = create_ID_string(row)

def create_ID_string(row) -> str:
    """Create a unique identifier string for a transaction row."""
    sender = int(row['Fra konto']) if not pd.isna(row['Fra konto']) else ''
    receiver = int(row['Til konto']) if not pd.isna(row['Til konto']) else ''
    amount = float(row['Beløp (NOK)'])
    amount = abs(amount) if sender == 36242393842 else amount
    amount = f"{abs(amount):.2f}".replace('.', ',') 
    date = row['Bokført']
    data_match_str = '-'.join([str(sender), str(receiver), amount, date])
    return data_match_str


def ensure_output_dir(path: str):
    os.makedirs(path, exist_ok=True)

col_width = {
    "Vekslingskurs": 14,
    "Bilagsnr.": 10,
    "Valuta": 10,
    "Kryss": 10,
    "Til konto": 18,
    "Fra konto": 18,
    "Arkivref.": 18,
    "Type": 16
}


def calculate_column_widths(group: pd.DataFrame, columns: List[str]) -> List[int]:
    """Calculate column widths based on maximum content length."""
    column_widths = []
    for column in columns:
        values = group[column].astype(str).tolist() + [column]
        max_len = max(len(v) for v in values)
        width = min(max(1 * max_len, 16), 40)
        column_widths.append(col_width.get(column, width))
    return column_widths


def format_cell_value(value, column: str) -> str:
    """Format cell value based on its type and column."""
    
    if (column in ["Arkivref.", "Fra konto", "Til konto"]) and not pd.isna(value):
        try:
            return str(int(float(value)))
        except Exception:
            return str(value)
    elif pd.isna(value):
        return ""
    elif isinstance(value, pd.Timestamp):
        return value.strftime("%d.%m.%Y")
    else:
        return str(value)


def truncate_cell_text(pdf: FPDF, value_str: str, max_width: int) -> str:
    """
    Truncate cell text to fit within max_width, adding ellipsis if necessary.
    """
    while pdf.get_string_width(value_str) > max_width - 2 and len(value_str) > 0:
        value_str = value_str[:-1]
    if len(value_str) > 3 and pdf.get_string_width(value_str) > max_width - 2:
        value_str = value_str[:-3] + "..."
    return value_str


def write_header_row(pdf: FPDF, columns: List[str], column_widths: List[int]):
    """Write the header row to the PDF."""
    
    pdf.set_font("Helvetica", "B", 5)
    for i, column in enumerate(columns):
        pdf.cell(column_widths[i], 5, column, border=1, align="C")
    pdf.ln()


def write_data_rows(pdf: FPDF, group: pd.DataFrame, columns: List[str], column_widths: List[int]):
    """Write the data rows to the PDF."""
    
    pdf.set_font("Helvetica", "", 5)
    for _, rad in group.iterrows():
        for i, column in enumerate(columns):
            value_str = format_cell_value(rad[column], column)
            max_width = column_widths[i]
            value_str = truncate_cell_text(pdf, value_str, max_width)
            pdf.cell(column_widths[i], 4, value_str, border=1, align="L")
        pdf.ln()


def create_transactions_pdf(group: pd.DataFrame, m: str, columns: List[str], output_dir: str):
    """Create a PDF for the transactions of a given month."""
    
    pdf = PDF(orientation="L")
    pdf.title = f"Transaksjonsoversikt {m}"
    pdf.add_page()
    pdf.set_font("Helvetica", "", 5)

    column_widths = calculate_column_widths(group, columns)
    write_header_row(pdf, columns, column_widths)
    write_data_rows(pdf, group, columns, column_widths)

    filnavn = os.path.join(output_dir, f"transaksjonsoversikt_{m}.pdf")
    pdf.output(filnavn)
    

def generate_pdfs(data: pd.DataFrame, output_dir: str):
    """Generate PDFs for each month in the data."""
    
    # Determine base columns (exclude 'm' and 'ID')
    base_columns = []
    for c in data.columns.tolist():
        if c not in ["m", "ID"]:
            base_columns.append(c)
            
    # Group by month in the order present in dataframe
    for m, group in data.groupby("m", sort=False):
        group = group.iloc[::-1].copy() # reverse rows in group
        group = group.drop(columns=["m"]) # drop month column
        group = group.drop(columns=["ID"]) # drop ID column
        columns = base_columns
        create_transactions_pdf(group, m, columns, output_dir)
            
def mark_payment_pdfs():
    matches = json.load(open('bilag_page_mapping.json'))
    pdf_file = list(Path(INPUT_DIR).glob("*.pdf"))[0]
    pdf_file = pymupdf.open(os.path.join(INPUT_DIR, pdf_file.name))
    
    for match in matches:
        page_number = match['page_number'] - 1
        bilagsnr = match['bilagsnr']
        page = pdf_file[page_number]
        # add bilagsnr text to page
        page.insert_text((400, 70), f"#{bilagsnr}", fontsize=32, color=(0, 0, 0))
        
    pdf_file.save(os.path.join(OUTPUT_DIR, "Marked_Betalingsbilag.pdf"))
    
    # remove mapping file
    os.remove('bilag_page_mapping.json')
    
def combine_pdfs(output_file: str):
    combined_pdf = pymupdf.open()
    all_pdfs = list(Path(OUTPUT_DIR).glob("transaksjonsoversikt_*.pdf"))
    
    for file in all_pdfs:
        pdf = pymupdf.open(file)
        for page in pdf:
            combined_pdf.insert_pdf(pdf, from_page=page.number, to_page=page.number)
        pdf.close()
    
    combined_pdf.save(output_file)
    combined_pdf.close()
    
    # delete individual pdfs
    for file in all_pdfs:
        os.remove(file)

def main():
    data = load_csv(CSV_FILE)
    data = prepare_data(data, BILAG_START)
    ensure_output_dir(OUTPUT_DIR)
    generate_pdfs(data, OUTPUT_DIR)
    combine_pdfs(os.path.join(OUTPUT_DIR, f"Transaksjonsoversikter_{YEAR}.pdf"))
    print("Alle transaksjonsoversikter er generert som PDF-er i liggende format!")


if __name__ == "__main__":
    main()
    mark_payment_pdfs()