import pandas as pd
import numpy as np
import os

# ============================================
# CONFIGURATION - UPDATE THESE PATHS
# ============================================
input_file = '/Users/xuqianqiancao/Desktop/98-401-X2021007_English_CSV_data.csv' # Raw long-format income count-based data by census tracts (CT)
output_file = '/Users/xuqianqiancao/Desktop/ScriptCleaned_98-401-X2021007_English_CSV_data.csv' # Script cleaned wide-format income level data by census tracts (CT)

# ============================================
# INCOME BRACKET DEFINITIONS
# ============================================
income_brackets = {
    158: {'range': 'Under $10,000', 'midpoint': 5000, 'min': 0, 'max': 10000},
    159: {'range': '$10,000 to $19,999', 'midpoint': 15000, 'min': 10000, 'max': 20000},
    160: {'range': '$20,000 to $29,999', 'midpoint': 25000, 'min': 20000, 'max': 30000},
    161: {'range': '$30,000 to $39,999', 'midpoint': 35000, 'min': 30000, 'max': 40000},
    162: {'range': '$40,000 to $49,999', 'midpoint': 45000, 'min': 40000, 'max': 50000},
    163: {'range': '$50,000 to $59,999', 'midpoint': 55000, 'min': 50000, 'max': 60000},
    164: {'range': '$60,000 to $69,999', 'midpoint': 65000, 'min': 60000, 'max': 70000},
    165: {'range': '$70,000 to $79,999', 'midpoint': 75000, 'min': 70000, 'max': 80000},
    166: {'range': '$80,000 to $89,999', 'midpoint': 85000, 'min': 80000, 'max': 90000},
    167: {'range': '$90,000 to $99,999', 'midpoint': 95000, 'min': 90000, 'max': 100000},
    169: {'range': '$100,000 to $149,999', 'midpoint': 125000, 'min': 100000, 'max': 150000},
    170: {'range': '$150,000 and over', 'midpoint': 200000, 'min': 150000, 'max': 250000}
}

print("="*70)
print("INCOME DATA PROCESSING SCRIPT")
print("="*70)

# ============================================
# STEP 1: READ AND FILTER DATA (WITH ENCODING FIX)
# ============================================
print("\n[1/4] Reading CSV file...")
print("    Trying different encodings...")

# Try multiple encodings in order
encodings_to_try = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252', 'utf-8-sig']

df = None
successful_encoding = None

for encoding in encodings_to_try:
    try:
        print(f"    Attempting: {encoding}")
        df = pd.read_csv(input_file, encoding=encoding, low_memory=False)
        successful_encoding = encoding
        print(f"    ✓ Success with {encoding} encoding!")
        break
    except UnicodeDecodeError:
        print(f"    ✗ Failed with {encoding}")
        continue
    except Exception as e:
        print(f"    ✗ Error with {encoding}: {str(e)}")
        continue

if df is None:
    print("\n✗ ERROR: Could not read file with any encoding.")
    print("Please check if the file is corrupted or try opening it in Excel first.")
else:
    print(f"    ✓ Read {len(df):,} rows using {successful_encoding} encoding")
    
    # Show column names to verify
    print(f"\n    Columns found: {', '.join(df.columns[:5])}...")
    
    # Filter for income characteristics (155-170)
    print("\n[2/4] Filtering for income characteristics (ID 155-170)...")
    
    # Check if CHARACTERISTIC_ID column exists
    if 'CHARACTERISTIC_ID' not in df.columns:
        print(f"\n✗ ERROR: 'CHARACTERISTIC_ID' column not found!")
        print(f"Available columns: {', '.join(df.columns)}")
    else:
        income_char_ids = list(range(155, 171))
        df_income = df[df['CHARACTERISTIC_ID'].isin(income_char_ids)].copy()
        print(f"    ✓ Kept {len(df_income):,} rows")
        
        if len(df_income) == 0:
            print("\n✗ WARNING: No income data found!")
            print("Checking CHARACTERISTIC_ID values in file...")
            print(f"Unique IDs found: {sorted(df['CHARACTERISTIC_ID'].unique())[:20]}")
        else:
            print(f"    ✓ Covers {df_income['DGUID'].nunique()} Census Tracts")
            
            # ============================================
            # STEP 2: RESHAPE TO WIDE FORMAT
            # ============================================
            print("\n[3/4] Reshaping data from long to wide format...")
            
            # Pivot the data
            df_wide = df_income.pivot_table(
                index=['DGUID', 'GEO_NAME'],
                columns='CHARACTERISTIC_ID',
                values='C1_COUNT_TOTAL',
                aggfunc='first'
            ).reset_index()
            
            # Rename columns with descriptive names
            column_mapping = {
                155: 'Total_Income_Groups',
                156: 'Without_Income',
                157: 'With_Income',
                158: 'Income_Under_10k',
                159: 'Income_10k_20k',
                160: 'Income_20k_30k',
                161: 'Income_30k_40k',
                162: 'Income_40k_50k',
                163: 'Income_50k_60k',
                164: 'Income_60k_70k',
                165: 'Income_70k_80k',
                166: 'Income_80k_90k',
                167: 'Income_90k_100k',
                168: 'Income_100k_Plus',
                169: 'Income_100k_150k',
                170: 'Income_150k_Plus'
            }
            
            df_wide.rename(columns=column_mapping, inplace=True)
            print(f"    ✓ Reshaped to {len(df_wide)} rows × {len(df_wide.columns)} columns")
            
            # ============================================
            # STEP 3: CALCULATE DERIVED STATISTICS
            # ============================================
            print("\n[4/4] Calculating income statistics...")
            
            # Convert to numeric
            income_cols = [col for col in df_wide.columns if col.startswith('Income_')]
            for col in income_cols:
                df_wide[col] = pd.to_numeric(df_wide[col], errors='coerce').fillna(0)
            
            # Calculate total people with income
            df_wide['Total_With_Income'] = df_wide['With_Income']
            
            # Calculate estimated mean income
            def calculate_mean_income(row):
                total_income = 0
                total_people = 0
                
                for char_id, bracket_info in income_brackets.items():
                    col_name = column_mapping.get(char_id, '')
                    if col_name and col_name in row:
                        count = row[col_name]
                        if pd.notna(count) and count > 0:
                            total_income += count * bracket_info['midpoint']
                            total_people += count
                
                return total_income / total_people if total_people > 0 else None
            
            df_wide['Estimated_Mean_Income'] = df_wide.apply(calculate_mean_income, axis=1)
            
            # Calculate estimated median income
            def calculate_median_income(row):
                total = row['Total_With_Income']
                if pd.isna(total) or total == 0:
                    return None
                
                median_position = total / 2
                cumulative = 0
                
                for char_id in sorted(income_brackets.keys()):
                    col_name = column_mapping.get(char_id, '')
                    if col_name and col_name in row:
                        count = row[col_name]
                        if pd.notna(count):
                            cumulative += count
                            if cumulative >= median_position:
                                return income_brackets[char_id]['midpoint']
                
                return None
            
            df_wide['Estimated_Median_Income'] = df_wide.apply(calculate_median_income, axis=1)
            
            # Calculate percentages
            df_wide['Pct_High_Income'] = (
                (df_wide['Income_100k_150k'] + df_wide['Income_150k_Plus']) / 
                df_wide['Total_With_Income'] * 100
            ).round(2)
            
            df_wide['Pct_Low_Income'] = (
                (df_wide['Income_Under_10k'] + df_wide['Income_10k_20k'] + df_wide['Income_20k_30k']) / 
                df_wide['Total_With_Income'] * 100
            ).round(2)
            
            # Calculate Gini coefficient
            def calculate_gini(row):
                incomes = []
                for char_id, bracket_info in income_brackets.items():
                    col_name = column_mapping.get(char_id, '')
                    if col_name and col_name in row:
                        count = row[col_name]
                        if pd.notna(count) and count > 0:
                            incomes.extend([bracket_info['midpoint']] * int(count))
                
                if len(incomes) < 2:
                    return None
                
                incomes = sorted(incomes)
                n = len(incomes)
                index = np.arange(1, n + 1)
                return (2 * np.sum(index * incomes)) / (n * np.sum(incomes)) - (n + 1) / n
            
            df_wide['Gini_Coefficient'] = df_wide.apply(calculate_gini, axis=1)
            
            print(f"    ✓ Calculated derived statistics")
            
            # ============================================
            # STEP 4: SAVE CLEAN DATA
            # ============================================
            print(f"\nSaving clean data to: {output_file}")
            df_wide.to_csv(output_file, index=False, encoding='utf-8')
            
            print("\n" + "="*70)
            print("SUCCESS! Data cleaned and saved.")
            print("="*70)
            
            # ============================================
            # SHOW SUMMARY STATISTICS
            # ============================================
            print("\nSUMMARY STATISTICS:")
            print("-" * 70)
            print(f"Census Tracts processed: {len(df_wide)}")
            
            if df_wide['Estimated_Mean_Income'].notna().sum() > 0:
                print(f"\nEstimated Mean Income:")
                print(f"  Mean:   ${df_wide['Estimated_Mean_Income'].mean():,.0f}")
                print(f"  Median: ${df_wide['Estimated_Mean_Income'].median():,.0f}")
                print(f"  Min:    ${df_wide['Estimated_Mean_Income'].min():,.0f}")
                print(f"  Max:    ${df_wide['Estimated_Mean_Income'].max():,.0f}")
                
                print(f"\nEstimated Median Income:")
                print(f"  Mean:   ${df_wide['Estimated_Median_Income'].mean():,.0f}")
                print(f"  Median: ${df_wide['Estimated_Median_Income'].median():,.0f}")
                
                print(f"\nHigh Income Percentage (>$100k):")
                print(f"  Mean: {df_wide['Pct_High_Income'].mean():.1f}%")
                print(f"  Min:  {df_wide['Pct_High_Income'].min():.1f}%")
                print(f"  Max:  {df_wide['Pct_High_Income'].max():.1f}%")
                
                print(f"\nLow Income Percentage (<$30k):")
                print(f"  Mean: {df_wide['Pct_Low_Income'].mean():.1f}%")
                print(f"  Min:  {df_wide['Pct_Low_Income'].min():.1f}%")
                print(f"  Max:  {df_wide['Pct_Low_Income'].max():.1f}%")
            
            # ============================================
            # PREVIEW DATA
            # ============================================
            print("\n" + "="*70)
            print("PREVIEW (First 5 Census Tracts):")
            print("="*70)
            display_cols = ['DGUID', 'GEO_NAME', 'Total_With_Income', 
                            'Estimated_Mean_Income', 'Estimated_Median_Income',
                            'Pct_High_Income', 'Pct_Low_Income']
            print(df_wide[display_cols].head().to_string(index=False))
            
            print("\n" + "="*70)
            print("NEXT STEPS:")
            print("="*70)
            print("1. Load the clean CSV into QGIS:")
            print("   Layer → Add Layer → Add Delimited Text Layer")
            print(f"   File: {output_file}")
            print("   Geometry: 'No geometry'")
            print("")
            print("2. Join to Census Tract shapefile using DGUID field")
            print("")
            print("3. Create maps using these fields:")
            print("   - Estimated_Median_Income (typical income)")
            print("   - Pct_High_Income (affluence)")
            print("   - Pct_Low_Income (poverty)")
            print("   - Gini_Coefficient (inequality)")
            print("="*70)