import pandas as pd

def fix_excel_columns():
    """Fix Excel column names to match the expected format"""
    excel_path = "/Users/lks/Documents/datacampProjects/crypto_sector_marketcap_data.xlsx"
    
    # Read the Excel file
    print("Reading Excel file...")
    df = pd.read_excel(excel_path)
    
    print("Original columns:", df.columns.tolist())
    print("Original shape:", df.shape)
    print("\nFirst few rows:")
    print(df.head())
    
    df = df.rename(columns={
      'Sector': 'sector',
      'Symbol': 'symbol',
      'Market Cap (USD)': 'market_cap'
  })
    
    # Remove unwanted columns 
    df = df[['symbol', 'sector', 'market_cap']]
    
    # Print modified dataframe
    print(f"\n Renamed dataframe: {df.shape}")
    print(df.head())
    
    # Save the corrected file
    df.to_excel(excel_path, index=False)
    print(f"\n✓ Updated Excel file with corrected columns: {excel_path}")

if __name__ == "__main__":
    fix_excel_columns()