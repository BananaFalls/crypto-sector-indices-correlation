import pandas as pd
import numpy as np
import ccxt
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import time
from typing import Dict, List, Tuple
import warnings
warnings.filterwarnings('ignore')

class CryptoSectorIndices:
    def __init__(self, excel_file_path: str):
        """Initialize the sector indices calculator"""
        self.excel_file_path = excel_file_path
        self.exchange = ccxt.binance()
        self.sector_data = None
        self.price_data = {}
        self.sector_indices = {}
        
    def load_sector_data(self) -> pd.DataFrame:
        """Load crypto sector and market cap data from Excel"""
        try:
            df = pd.read_excel(self.excel_file_path)
            print(f"Loaded {len(df)} cryptocurrencies from Excel file")
            print("Columns:", df.columns.tolist())
            print("\nFirst few rows:")
            print(df.head())
            
            # Check if we have the expected columns
            expected_columns = ['symbol', 'sector', 'market_cap']
            missing_columns = [col for col in expected_columns if col not in df.columns]
            
            if missing_columns:
                print(f"Missing expected columns: {missing_columns}")
                print("Please run fix_excel_columns.py first to standardize column names")
                return None
            
            # Clean up data
            df = df.dropna(subset=['symbol', 'sector'])
            df['symbol'] = df['symbol'].astype(str).str.upper().str.strip()
            df['market_cap'] = pd.to_numeric(df['market_cap'], errors='coerce').fillna(1.0)
            
            print(f"Using {len(df)} valid entries")
            
            self.sector_data = df
            return df
            
        except Exception as e:
            print(f"Error loading Excel file: {e}")
            return None
    
    def get_binance_symbol(self, crypto_symbol: str) -> str:
        """Convert crypto symbol to Binance trading pair format"""
        # Remove common suffixes and convert to uppercase
        symbol = crypto_symbol.upper().replace('USD', '').replace('USDT', '')
        
        # Handle special cases
        symbol_mapping = {
            'BTC': 'BTCUSDT',
            'ETH': 'ETHUSDT', 
            'BNB': 'BNBUSDT',
            'ADA': 'ADAUSDT',
            'SOL': 'SOLUSDT',
            'XRP': 'XRPUSDT',
            'DOT': 'DOTUSDT',
            'LINK': 'LINKUSDT',
            'MATIC': 'POLUSDT',  # Polygon rebranded to POL
            'POL': 'POLUSDT',
            'AVAX': 'AVAXUSDT',
            'ATOM': 'ATOMUSDT',
            'NEAR': 'NEARUSDT',
            'FTM': 'FTMUSDT',
            'ALGO': 'ALGOUSDT',
            'VET': 'VETUSDT',
            'ICP': 'ICPUSDT',
            'THETA': 'THETAUSDT',
            'FIL': 'FILUSDT',
            'MANA': 'MANAUSDT',
            'SAND': 'SANDUSDT',
            'AXS': 'AXSUSDT',
            'RUNE': 'RUNEUSDT',
            'LUNA': 'LUNAUSDT',
            'UNI': 'UNIUSDT',
            'AAVE': 'AAVEUSDT',
            'SUSHI': 'SUSHIUSDT',
            'COMP': 'COMPUSDT',
            'MKR': 'MKRUSDT',
            'CFG': 'CFGUSDT',
            'MPL': 'MPLUSDT',
            'BDX': 'BDXUSDT',
            # Skip problematic ones
            'DAI': None,     # Stablecoin, skip
            'FDUSD': None,   # Binance stablecoin, skip  
            'XMR': None      # Delisted from Binance
        }
        
        if symbol in symbol_mapping:
            return symbol_mapping[symbol]
        else:
            return f"{symbol}USDT"
    
    def save_price_data_to_csv(self, filename: str = 'crypto_price_data.csv'):
        """Save all price data to a single CSV file"""
        if not self.price_data:
            print("No price data to save")
            return
        
        print(f"\nSaving price data to {filename}...")
        
        # Combine all price data into one DataFrame
        all_data = []
        for symbol, df in self.price_data.items():
            df_copy = df.copy()
            df_copy['symbol'] = symbol
            df_copy = df_copy.reset_index()
            all_data.append(df_copy)
        
        combined_df = pd.concat(all_data, ignore_index=True)
        combined_df.to_csv(filename, index=False)
        print(f"✓ Saved price data for {len(self.price_data)} symbols to {filename}")
    
    def load_price_data_from_csv(self, filename: str = 'crypto_price_data.csv') -> Dict:
        """Load price data from CSV file"""
        try:
            print(f"\nLoading price data from {filename}...")
            df = pd.read_csv(filename)
            df['date'] = pd.to_datetime(df['date'])
            
            price_data = {}
            for symbol in df['symbol'].unique():
                symbol_df = df[df['symbol'] == symbol].copy()
                symbol_df = symbol_df.set_index('date')
                symbol_df = symbol_df.drop('symbol', axis=1)
                price_data[symbol] = symbol_df
            
            print(f"✓ Loaded price data for {len(price_data)} symbols")
            self.price_data = price_data
            return price_data
            
        except FileNotFoundError:
            print(f"✗ File {filename} not found. Will need to fetch fresh data.")
            return {}
        except Exception as e:
            print(f"✗ Error loading data from {filename}: {e}")
            return {}

    def fetch_historical_data(self, symbols: List[str], days: int = 365, save_to_csv: bool = True) -> Dict:
        """Fetch historical price data from Binance"""
        print(f"\nFetching historical data for {len(symbols)} symbols...")
        price_data = {}
        failed_symbols = []
        
        # Calculate start time
        end_time = int(time.time() * 1000)
        start_time = end_time - (days * 24 * 60 * 60 * 1000)
        
        for i, symbol in enumerate(symbols):
            try:
                binance_symbol = self.get_binance_symbol(symbol)
                
                # Skip if symbol is not supported (None)
                if binance_symbol is None:
                    failed_symbols.append(symbol)
                    print(f"✗ Skipping {symbol} (not available on Binance)")
                    continue
                    
                print(f"Fetching {symbol} ({binance_symbol}) - {i+1}/{len(symbols)}")
                
                # Fetch OHLCV data
                ohlcv = self.exchange.fetch_ohlcv(
                    binance_symbol, 
                    '1d',
                    since=start_time,
                    limit=days
                )
                
                if ohlcv:
                    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                    df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
                    df = df.set_index('date')
                    price_data[symbol] = df
                    print(f"✓ Successfully fetched {len(df)} days for {symbol}")
                else:
                    failed_symbols.append(symbol)
                    print(f"✗ No data for {symbol}")
                
                # Rate limiting
                time.sleep(0.1)
                
            except Exception as e:
                failed_symbols.append(symbol)
                print(f"✗ Failed to fetch {symbol}: {e}")
                continue
        
        print(f"\nSuccessfully fetched data for {len(price_data)} symbols")
        if failed_symbols:
            print(f"Failed symbols: {failed_symbols}")
        
        self.price_data = price_data
        
        # Save to CSV if requested
        if save_to_csv and price_data:
            self.save_price_data_to_csv()
        
        return price_data
    
    def calculate_sector_indices(self) -> Dict[str, pd.DataFrame]:
        """Calculate market cap weighted sector indices"""
        if self.sector_data is None or not self.price_data:
            print("Error: Need sector data and price data first")
            return {}
        
        print("\nCalculating sector indices...")
        sector_indices = {}
        
        # Get unique sectors
        sectors = self.sector_data['sector'].unique()
        print(f"Found sectors: {sectors}")
        
        # Get common date range across all assets
        all_dates = None
        for symbol, df in self.price_data.items():
            if all_dates is None:
                all_dates = df.index
            else:
                all_dates = all_dates.intersection(df.index)
        
        if len(all_dates) == 0:
            print("Error: No common dates found across assets")
            return {}
        
        print(f"Using {len(all_dates)} common dates from {all_dates.min()} to {all_dates.max()}")
        
        for sector in sectors:
            if pd.isna(sector):
                continue
                
            print(f"\nProcessing sector: {sector}")
            
            # Get assets in this sector
            sector_assets = self.sector_data[self.sector_data['sector'] == sector]
            
            # Initialize sector index
            sector_index = pd.Series(index=all_dates, dtype=float, name=f"{sector}_Index")
            sector_index.iloc[0] = 100  # Start at 100
            
            valid_assets = []
            weights = []
            
            # Check which assets have price data
            for _, asset in sector_assets.iterrows():
                symbol = asset['symbol']
                if symbol in self.price_data:
                    market_cap = float(asset['market_cap']) if pd.notna(asset['market_cap']) else 1.0
                    valid_assets.append(symbol)
                    weights.append(market_cap)
                    print(f"  ✓ {symbol}: Market Cap ${market_cap:,.0f}")
                else:
                    print(f"  ✗ {symbol}: No price data")
            
            if not valid_assets:
                print(f"  No valid assets for sector {sector}")
                continue
            
            # Normalize weights
            total_weight = sum(weights)
            weights = [w/total_weight for w in weights]
            
            print(f"  Using {len(valid_assets)} assets with normalized weights")
            
            # Calculate weighted returns for each day
            for i in range(1, len(all_dates)):
                current_date = all_dates[i]
                prev_date = all_dates[i-1]
                
                weighted_return = 0
                total_weight_available = 0
                
                for asset, weight in zip(valid_assets, weights):
                    if (current_date in self.price_data[asset].index and 
                        prev_date in self.price_data[asset].index):
                        
                        curr_price = self.price_data[asset].loc[current_date, 'close']
                        prev_price = self.price_data[asset].loc[prev_date, 'close']
                        
                        if prev_price > 0:
                            asset_return = (curr_price - prev_price) / prev_price
                            weighted_return += weight * asset_return
                            total_weight_available += weight
                
                if total_weight_available > 0:
                    # Normalize by available weight
                    daily_return = weighted_return / total_weight_available
                    sector_index.iloc[i] = sector_index.iloc[i-1] * (1 + daily_return)
                else:
                    # If no data available, carry forward previous value
                    sector_index.iloc[i] = sector_index.iloc[i-1]
            
            sector_indices[sector] = sector_index
            print(f"  Final value: {sector_index.iloc[-1]:.2f} ({((sector_index.iloc[-1]/100-1)*100):+.1f}%)")
        
        self.sector_indices = sector_indices
        return sector_indices
    
    def plot_sector_performance(self, save_path: str = None):
        """Plot all sector indices performance with enhanced aesthetics"""
        if not self.sector_indices:
            print("Error: No sector indices calculated")
            return
        
        # Set style for better aesthetics
        plt.style.use('seaborn-v0_8-darkgrid')
        fig, ax = plt.subplots(figsize=(16, 10))
        
        # Define a better color palette
        colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', 
                 '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf',
                 '#aec7e8', '#ffbb78', '#98df8a', '#ff9896', '#c5b0d5']
        
        # Plot each sector index with enhanced styling
        for i, (sector, index_series) in enumerate(self.sector_indices.items()):
            color = colors[i % len(colors)]
            ax.plot(index_series.index, index_series.values, 
                   label=f"{sector}", linewidth=3, color=color, alpha=0.8)
        
        # Enhanced title and labels
        ax.set_title('Crypto Sector Indices Performance (Market Cap Weighted)', 
                    fontsize=20, fontweight='bold', pad=20, color='#2c3e50')
        ax.set_xlabel('Date', fontsize=14, fontweight='semibold', color='#34495e')
        ax.set_ylabel('Index Value (Base = 100)', fontsize=14, fontweight='semibold', color='#34495e')
        
        # Enhanced legend
        legend = ax.legend(bbox_to_anchor=(1.02, 1), loc='upper left', 
                          frameon=True, fancybox=True, shadow=True,
                          fontsize=11, title='Sectors', title_fontsize=12)
        legend.get_frame().set_facecolor('white')
        legend.get_frame().set_alpha(0.9)
        
        # Enhanced grid
        ax.grid(True, alpha=0.3, linestyle='-', linewidth=0.5)
        ax.set_facecolor('#fafafa')
        
        # Format x-axis
        ax.tick_params(axis='x', rotation=45, labelsize=10)
        ax.tick_params(axis='y', labelsize=10)
        
        # Add baseline at 100
        ax.axhline(y=100, color='black', linestyle='--', alpha=0.5, linewidth=1)
        ax.text(ax.get_xlim()[0], 102, 'Baseline (100)', fontsize=9, alpha=0.7)
        
        # Enhanced performance statistics box
        perf_data = []
        for sector, index_series in self.sector_indices.items():
            total_return = ((index_series.iloc[-1] / 100) - 1) * 100
            perf_data.append((sector, total_return))
        
        # Sort by performance
        perf_data.sort(key=lambda x: x[1], reverse=True)
        
        perf_text = "📊 Performance Summary\n" + "─" * 25 + "\n"
        for sector, return_pct in perf_data:
            emoji = "🟢" if return_pct > 0 else "🔴" if return_pct < -5 else "🟡"
            perf_text += f"{emoji} {sector}: {return_pct:+.1f}%\n"
        
        # Position performance box better
        textstr = perf_text
        props = dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.9, 
                    edgecolor='gray', linewidth=1)
        ax.text(0.02, 0.98, textstr, transform=ax.transAxes, fontsize=10,
               verticalalignment='top', bbox=props, family='monospace')
        
        # Add date range info
        start_date = list(self.sector_indices.values())[0].index[0].strftime('%b %Y')
        end_date = list(self.sector_indices.values())[0].index[-1].strftime('%b %Y')
        ax.text(0.99, 0.02, f"Period: {start_date} - {end_date}", 
               transform=ax.transAxes, ha='right', va='bottom',
               fontsize=9, alpha=0.7, style='italic')
        
        # Adjust layout
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight', 
                       facecolor='white', edgecolor='none')
            print(f"Chart saved to: {save_path}")
        
        plt.show()
    
    def plot_correlation_matrix(self, save_path: str = None):
        """Create and plot correlation matrix of sector indices"""
        if not self.sector_indices:
            print("Error: No sector indices calculated")
            return
        
        # Create DataFrame with all sector indices
        indices_df = pd.DataFrame(self.sector_indices)
        
        # Calculate daily returns for correlation analysis
        returns_df = indices_df.pct_change().dropna()
        
        # Calculate correlation matrix
        correlation_matrix = returns_df.corr()
        
        # Create the plot
        plt.style.use('default')
        fig, ax = plt.subplots(figsize=(12, 10))
        
        # Create heatmap
        mask = np.triu(np.ones_like(correlation_matrix, dtype=bool))  # Upper triangle mask
        
        heatmap = sns.heatmap(correlation_matrix, 
                             mask=mask,
                             annot=True, 
                             cmap='RdYlBu_r',
                             center=0,
                             square=True,
                             fmt='.3f',
                             cbar_kws={'shrink': 0.8, 'label': 'Correlation Coefficient'},
                             annot_kws={'fontsize': 10, 'fontweight': 'bold'})
        
        # Enhance the plot
        ax.set_title('Crypto Sector Indices Correlation Matrix\n(Based on Daily Returns)', 
                    fontsize=16, fontweight='bold', pad=20, color='#2c3e50')
        
        # Rotate labels for better readability
        ax.set_xticklabels(ax.get_xticklabels(), rotation=45, ha='right', fontsize=11)
        ax.set_yticklabels(ax.get_yticklabels(), rotation=0, fontsize=11)
        
        # Add interpretation guide
        interpretation_text = """
Correlation Interpretation:
🔴 > 0.7: Strong positive correlation
🟡 0.3-0.7: Moderate correlation  
🟢 < 0.3: Weak correlation
        """
        
        ax.text(1.02, 0.5, interpretation_text, transform=ax.transAxes,
               fontsize=9, verticalalignment='center',
               bbox=dict(boxstyle='round,pad=0.5', facecolor='lightblue', alpha=0.7))
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight', 
                       facecolor='white', edgecolor='none')
            print(f"Correlation matrix saved to: {save_path}")
        
        plt.show()
        
        # Print correlation insights
        print("\n📊 Correlation Analysis Insights:")
        print("=" * 40)
        
        # Find highest and lowest correlations (excluding diagonal)
        corr_values = correlation_matrix.values
        np.fill_diagonal(corr_values, np.nan)  # Remove diagonal
        
        # Get upper triangle indices (avoid duplicates)
        upper_tri_indices = np.triu_indices_from(corr_values, k=1)
        upper_tri_values = corr_values[upper_tri_indices]
        
        # Find max and min correlations
        max_corr_idx = np.nanargmax(upper_tri_values)
        min_corr_idx = np.nanargmin(upper_tri_values)
        
        max_corr_sectors = (correlation_matrix.index[upper_tri_indices[0][max_corr_idx]], 
                           correlation_matrix.columns[upper_tri_indices[1][max_corr_idx]])
        min_corr_sectors = (correlation_matrix.index[upper_tri_indices[0][min_corr_idx]], 
                           correlation_matrix.columns[upper_tri_indices[1][min_corr_idx]])
        
        print(f"🔗 Highest correlation: {max_corr_sectors[0]} ↔ {max_corr_sectors[1]} "
              f"({upper_tri_values[max_corr_idx]:.3f})")
        print(f"🔀 Lowest correlation: {min_corr_sectors[0]} ↔ {min_corr_sectors[1]} "
              f"({upper_tri_values[min_corr_idx]:.3f})")
        
        # Average correlation
        avg_correlation = np.nanmean(upper_tri_values)
        print(f"📈 Average correlation: {avg_correlation:.3f}")
        
        return correlation_matrix
    
    def get_performance_summary(self) -> pd.DataFrame:
        """Get performance summary of all sector indices"""
        if not self.sector_indices:
            return pd.DataFrame()
        
        summary_data = []
        
        for sector, index_series in self.sector_indices.items():
            start_value = index_series.iloc[0]
            end_value = index_series.iloc[-1]
            total_return = ((end_value / start_value) - 1) * 100
            
            # Calculate volatility (annualized)
            returns = index_series.pct_change().dropna()
            volatility = returns.std() * np.sqrt(252) * 100
            
            # Calculate max drawdown
            cummax = index_series.expanding().max()
            drawdown = (index_series - cummax) / cummax * 100
            max_drawdown = drawdown.min()
            
            summary_data.append({
                'Sector': sector,
                'Total Return (%)': total_return,
                'Annualized Volatility (%)': volatility,
                'Max Drawdown (%)': max_drawdown,
                'Final Index Value': end_value
            })
        
        return pd.DataFrame(summary_data).sort_values('Total Return (%)', ascending=False)

def main():
    # Initialize the sector indices calculator
    excel_path = "/Users/lks/Documents/datacampProjects/crypto_sector_marketcap_data.xlsx"
    
    calculator = CryptoSectorIndices(excel_path)
    
    # Load sector data
    print("Loading sector data from Excel...")
    sector_df = calculator.load_sector_data()
    
    if sector_df is None:
        print("Failed to load sector data. Please check the Excel file.")
        return
    
    # Get unique symbols for price fetching
    symbols = sector_df['symbol'].dropna().unique().tolist()
    print(f"\nFound {len(symbols)} unique symbols")
    
    # Load cached data only
    cached_data = calculator.load_price_data_from_csv()
    
    if not cached_data:
        print("Error: No cached price data found. Please ensure crypto_price_data.csv exists.")
        print("Run the fetching script first to generate the price data CSV file.")
        return
    else:
        print("Using cached price data.")
        available_symbols = [s for s in symbols if s in cached_data]
        missing_symbols = [s for s in symbols if s not in cached_data]
        
        print(f"Available symbols: {len(available_symbols)}/{len(symbols)}")
        if missing_symbols:
            print(f"Missing symbols (will be skipped): {missing_symbols}")
    
    # Calculate sector indices
    sector_indices = calculator.calculate_sector_indices()
    
    if sector_indices:
        print(f"\nSuccessfully calculated indices for {len(sector_indices)} sectors")
        
        # Show performance summary
        summary = calculator.get_performance_summary()
        print("\nPerformance Summary:")
        print(summary.to_string(index=False, float_format='%.2f'))
        
        # Plot sector performance
        calculator.plot_sector_performance('crypto_sector_indices_performance.png')
        
        # Plot correlation matrix
        print("\n" + "="*50)
        print("Creating correlation matrix...")
        correlation_matrix = calculator.plot_correlation_matrix('crypto_sector_correlation_matrix.png')
        
        # Save indices to CSV
        all_indices_df = pd.DataFrame(sector_indices)
        all_indices_df.to_csv('crypto_sector_indices.csv')
        print(f"\nSector indices data saved to: crypto_sector_indices.csv")
        
        # Save correlation matrix to CSV
        if correlation_matrix is not None:
            correlation_matrix.to_csv('crypto_sector_correlation_matrix.csv')
            print(f"Correlation matrix saved to: crypto_sector_correlation_matrix.csv")
        
    else:
        print("Failed to calculate sector indices")

if __name__ == "__main__":
    main()