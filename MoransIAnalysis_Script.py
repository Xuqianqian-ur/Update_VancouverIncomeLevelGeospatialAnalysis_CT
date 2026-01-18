# ============================================
# MORAN'S I SPATIAL AUTOCORRELATION TEST
# For Vancouver Census Tract Income Data
# ============================================

from qgis.core import *
from qgis.utils import iface
import processing
import tempfile
import os

print("="*70)
print("MORAN'S I SPATIAL AUTOCORRELATION ANALYSIS")
print("="*70)

# ============================================
# STEP 1: GET YOUR LAYER
# ============================================

# CHANGE THIS to your actual layer name
layer_name = 'lct_000b21a_e'

# Try to get the layer
layers = QgsProject.instance().mapLayersByName(layer_name)

if not layers:
    print(f"\n✗ ERROR: Layer '{layer_name}' not found!")
    print("\nAvailable layers:")
    for layer in QgsProject.instance().mapLayers().values():
        print(f"  - {layer.name()}")
    print("\nPlease update 'layer_name' variable and run again.")
else:
    layer = layers[0]
    print(f"\n✓ Layer found: {layer.name()}")
    print(f"  Features: {layer.featureCount()}")

    # ============================================
    # STEP 2: CONFIGURE ANALYSIS
    # ============================================
    
    # CHANGE THIS to your income field name
    income_field = 'join_Estimated_Median_Income'
    
    # Or if from a join, it might be:
    # income_field = 'income_Estimated_Median_Income'
    
    print(f"\n[1/4] Checking income field: {income_field}")
    
    # Check if field exists
    field_names = [field.name() for field in layer.fields()]
    
    if income_field not in field_names:
        print(f"\n✗ ERROR: Field '{income_field}' not found!")
        print("\nAvailable fields:")
        for fname in field_names:
            if 'income' in fname.lower() or 'median' in fname.lower():
                print(f"  - {fname}")
        print("\nPlease update 'income_field' variable and run again.")
    else:
        print(f"  ✓ Field found")
        
        # ============================================
        # STEP 3: EXPORT TO TEMPORARY FILE
        # ============================================
        
        print("\n[2/4] Preparing data...")
        
        # Create temporary file
        temp_path = os.path.join(tempfile.gettempdir(), 'temp_moran_analysis.gpkg')
        
        # Export layer
        QgsVectorFileWriter.writeAsVectorFormat(
            layer, 
            temp_path, 
            'UTF-8', 
            layer.crs(), 
            'GPKG'
        )
        
        print(f"  ✓ Temporary file created")
        
        # ============================================
        # STEP 4: RUN MORAN'S I USING GEOPANDAS & PYSAL
        # ============================================
        
        print("\n[3/4] Calculating Moran's I...")
        
        try:
            # Import required libraries
            import geopandas as gpd
            import pandas as pd
            from libpysal.weights import Queen
            from esda.moran import Moran
            import numpy as np
            
            print("  ✓ Libraries loaded")
            
            # Read the data
            gdf = gpd.read_file(temp_path)
            print(f"  ✓ Read {len(gdf)} features")
            
            # Remove features with null income values
            gdf_clean = gdf[gdf[income_field].notna()].copy()
            null_count = len(gdf) - len(gdf_clean)
            
            if null_count > 0:
                print(f"  ⚠ Removed {null_count} features with NULL income values")
            
            print(f"  ✓ Analyzing {len(gdf_clean)} features")
            
            # Create spatial weights matrix (Queen contiguity)
            print("  ⏳ Creating spatial weights matrix...")
            w = Queen.from_dataframe(gdf_clean)
            w.transform = 'r'  # Row-standardize
            print(f"  ✓ Spatial weights created ({w.n} features)")
            
            # Get income values
            y = gdf_clean[income_field].values
            
            # Calculate Moran's I
            print("  ⏳ Computing Moran's I statistic...")
            moran = Moran(y, w, permutations=999)
            
            # ============================================
            # STEP 5: DISPLAY RESULTS
            # ============================================
            
            print("\n[4/4] Analysis complete!")
            
            print("\n" + "="*70)
            print("MORAN'S I TEST RESULTS")
            print("="*70)
            
            print(f"\nMoran's I statistic:     {moran.I:.4f}")
            print(f"Expected value (E[I]):   {moran.EI:.4f}")
            print(f"Variance:                {moran.VI_norm:.6f}")
            print(f"Z-score:                 {moran.z_norm:.4f}")
            print(f"P-value (2-tailed):      {moran.p_norm:.6f}")
            print(f"P-value (permutation):   {moran.p_sim:.6f}")
            
            # Interpretation of Moran's I value
            print("\n" + "-"*70)
            print("INTERPRETATION OF MORAN'S I VALUE:")
            print("-"*70)
            
            if moran.I > 0.7:
                strength = "Very Strong"
            elif moran.I > 0.5:
                strength = "Strong"
            elif moran.I > 0.3:
                strength = "Moderate"
            elif moran.I > 0.1:
                strength = "Weak"
            else:
                strength = "Very Weak"
            
            if moran.I > 0:
                pattern = "Positive spatial autocorrelation (clustering)"
            elif moran.I < 0:
                pattern = "Negative spatial autocorrelation (dispersion)"
            else:
                pattern = "No spatial pattern (random)"
            
            print(f"\nPattern: {pattern}")
            print(f"Strength: {strength}")
            print(f"\nMoran's I = {moran.I:.4f}")
            print(f"  Where: -1 = Perfect dispersion")
            print(f"          0 = Random pattern")
            print(f"         +1 = Perfect clustering")
            
            # Statistical significance
            print("\n" + "-"*70)
            print("STATISTICAL SIGNIFICANCE:")
            print("-"*70)
            
            if moran.p_norm < 0.001:
                sig_level = "99.9% confidence (p < 0.001)"
                sig_stars = "***"
            elif moran.p_norm < 0.01:
                sig_level = "99% confidence (p < 0.01)"
                sig_stars = "**"
            elif moran.p_norm < 0.05:
                sig_level = "95% confidence (p < 0.05)"
                sig_stars = "*"
            else:
                sig_level = "Not significant (p ≥ 0.05)"
                sig_stars = "ns"
            
            print(f"\nSignificance level: {sig_level} {sig_stars}")
            print(f"Z-score: {moran.z_norm:.4f}")
            
            if abs(moran.z_norm) > 2.58:
                z_interp = "(Very strong evidence against random pattern)"
            elif abs(moran.z_norm) > 1.96:
                z_interp = "(Strong evidence against random pattern)"
            elif abs(moran.z_norm) > 1.65:
                z_interp = "(Moderate evidence against random pattern)"
            else:
                z_interp = "(Weak evidence against random pattern)"
            
            print(f"  {z_interp}")
            
            # Substantive interpretation
            print("\n" + "="*70)
            print("WHAT THIS MEANS FOR VANCOUVER INCOME DISTRIBUTION:")
            print("="*70)
            
            if moran.I > 0 and moran.p_norm < 0.05:
                print("\n✓ Statistically significant positive spatial autocorrelation detected!")
                print("\nThis means:")
                print("  • High-income Census Tracts tend to be near other high-income CTs")
                print("  • Low-income Census Tracts tend to be near other low-income CTs")
                print("  • Income exhibits geographic clustering in Vancouver")
                print("  • There is spatial segregation by income level")
                
                if moran.I > 0.5:
                    print("\n  The clustering is STRONG - income geography is highly structured")
                elif moran.I > 0.3:
                    print("\n  The clustering is MODERATE - clear but not extreme segregation")
                else:
                    print("\n  The clustering is WEAK - some geographic pattern exists")
                    
            elif moran.I < 0 and moran.p_norm < 0.05:
                print("\n✓ Statistically significant negative spatial autocorrelation detected!")
                print("\nThis means:")
                print("  • High-income areas tend to be surrounded by low-income areas")
                print("  • Creates a checkerboard-like pattern")
                print("  • This is RARE and unusual for income data")
                
            else:
                print("\n✗ No statistically significant spatial pattern detected")
                print("\nThis means:")
                print("  • Income appears randomly distributed across Vancouver")
                print("  • No clear geographic clustering of similar incomes")
                print("  • Or: Sample size too small / data too noisy to detect pattern")
            
            # Additional statistics
            print("\n" + "-"*70)
            print("ADDITIONAL STATISTICS:")
            print("-"*70)
            print(f"\nNumber of Census Tracts analyzed: {len(gdf_clean)}")
            print(f"Median income (analyzed CTs): ${np.median(y):,.0f}")
            print(f"Mean income (analyzed CTs): ${np.mean(y):,.0f}")
            print(f"Standard deviation: ${np.std(y):,.0f}")
            print(f"Range: ${np.min(y):,.0f} - ${np.max(y):,.0f}")
            
            print(f"\nAverage number of neighbors: {w.cardinalities.mean():.1f}")
            print(f"Min neighbors: {w.cardinalities.min()}")
            print(f"Max neighbors: {w.cardinalities.max()}")
            
            # Permutation test info
            print(f"\nPermutation tests run: {moran.permutations}")
            print(f"Permutation p-value: {moran.p_sim:.6f}")
            
            print("\n" + "="*70)
            print("ANALYSIS COMPLETE")
            print("="*70)
            
            print("\nNext steps:")
            print("  1. Run Hot Spot Analysis (Getis-Ord Gi*) to find WHERE clusters are")
            print("  2. Create LISA maps to identify specific high-income and low-income clusters")
            print("  3. Compare to socioeconomic/geographic features (transit, parks, etc.)")
            
            # Clean up
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
        except ImportError as e:
            print(f"\n✗ ERROR: Required library not found: {e}")
            print("\nRequired libraries: geopandas, libpysal, esda")
            print("These should be included with QGIS, but may need installation.")
            print("\nTry running in OSGeo4W Shell:")
            print("  python3 -m pip install libpysal esda geopandas")
            
        except Exception as e:
            print(f"\n✗ ERROR: {type(e).__name__}: {str(e)}")
            import traceback
            print("\nFull error:")
            print(traceback.format_exc())

print("\n" + "="*70)