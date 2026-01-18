import pandas as pd

# Load the cleaned data
df = pd.read_csv('/Users/xuqianqiancao/Desktop/ScriptCleaned_98-401-X2021007_English_CSV_data.csv') # Script cleaned wide-format income level data by census tracts (CT)

# Check sample DGUIDs
print("Sample DGUIDs:")
print(df['DGUID'].head(10))

print("\nSample GEO_NAMES:")
print(df['GEO_NAME'].head(10))

# Filter to Vancouver (DGUID contains 933 for Vancouver CMA)
df_vancouver = df[df['DGUID'].str.contains('933', na=False)]

print(f"\nTotal CTs: {len(df)}")
print(f"Vancouver CTs: {len(df_vancouver)}")

# Save Vancouver only
df_vancouver.to_csv('/Users/xuqianqiancao/Desktop/ScriptCleanedVancouver_CT_Income_Only_ScriptCleaned_98-401-X2021007_English_CSV_data.csv', index=False) # Script cleaned, filtered Vancouver-only, wide-format income level data by census tracts (CT)
print("\nVancouver data saved!")