import pandas as pd
import numpy as np
import ccxt
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Tuple
import warnings
import time
warnings.filterwarnings('ignore')

class CryptoPortfolioBacktest:
    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital
        self.portfolio_data = {}
        self.price_data = {}
        self.market_caps = {}
        self.results = {}
        
        # Portfolio composition from your images (using Binance symbols)
        self.portfolio_config = {
            'HYPE/USDT': {'leverage': 10, 'position': 'long'},
            'BTC/USDT': {'leverage': 40, 'position': 'long'},
            'AVAX/USDT': {'leverage': 10, 'position': 'short'},
            'XRP/USDT': {'leverage': 20, 'position': 'short'},
            'SUI/USDT': {'leverage': 10, 'position': 'short'},
            'LINK/USDT': {'leverage': 10, 'position': 'short'},
            'TON/USDT': {'leverage': 10, 'position': 'short'},
            'SEI/USDT': {'leverage': 10, 'position': 'short'},
            'ADA/USDT': {'leverage': 10, 'position': 'short'},
            'HBAR/USDT': {'leverage': 5, 'position': 'short'}
        }
        
        # Current market caps (in billions USD) - August 2025
        self.market_cap_data = {
            'BTC/USDT': 2345.88,  # Bitcoin - $2.35T
            'XRP/USDT': 184.66,   # XRP - $184.66B
            'ADA/USDT': 34.14,    # Cardano - $34.14B
            'AVAX/USDT': 10.11,   # Avalanche - $10.11B
            'LINK/USDT': 14.83,   # Chainlink - $14.83B
            'TON/USDT': 8.90,     # Toncoin - $8.90B
            'HBAR/USDT': 10.59,   # Hedera - $10.59B
            'SUI/USDT': 13.12,    # Sui - $13.12B
            'SEI/USDT': 1.95,     # Sei - $1.95B
            'HYPE/USDT': 15.92    # Hyperliquid - $15.92B
        }
        
        # Initialize Binance exchange
        self.exchange = ccxt.binance({
            'sandbox': False,
            'rateLimit': 1200,
            'enableRateLimit': True,
        })
        
    def fetch_price_data(self, start_date: str, end_date: str) -> Dict:
        """Fetch historical price data for all assets using CCXT Binance"""
        print("Fetching price data from Binance...")
        
        # Convert dates to timestamps
        start_ts = int(datetime.strptime(start_date, '%Y-%m-%d').timestamp() * 1000)
        end_ts = int(datetime.strptime(end_date, '%Y-%m-%d').timestamp() * 1000)
        
        price_data = {}
        
        for symbol in self.portfolio_config.keys():
            try:
                print(f"Fetching {symbol}...")
                
                # Fetch OHLCV data
                ohlcv = self.exchange.fetch_ohlcv(
                    symbol, 
                    timeframe='1d', 
                    since=start_ts,
                    limit=1000
                )
                
                if ohlcv:
                    # Convert to DataFrame
                    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                    df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
                    df.set_index('datetime', inplace=True)
                    
                    # Filter by end date
                    df = df[df.index <= end_date]
                    
                    if len(df) > 0:
                        price_data[symbol] = df['close']
                        print(f"✓ {symbol}: {len(df)} days of data")
                    else:
                        print(f"✗ {symbol}: No data in date range")
                else:
                    print(f"✗ {symbol}: No data available")
                    
                # Rate limiting
                time.sleep(0.1)
                
            except Exception as e:
                print(f"✗ {symbol}: Error fetching data - {str(e)}")
                
        return price_data
    
    def calculate_returns(self, price_data: Dict) -> Dict:
        """Calculate daily returns for each asset"""
        returns = {}
        for symbol, prices in price_data.items():
            returns[symbol] = prices.pct_change().dropna()
        return returns
    
    def simulate_leveraged_position(self, returns: pd.Series, leverage: int, position: str) -> pd.Series:
        """Simulate leveraged position returns"""
        if position == 'long':
            leveraged_returns = returns * leverage
        else:  # short position
            leveraged_returns = -returns * leverage
            
        # Apply liquidation threshold (assume 90% loss triggers liquidation)
        leveraged_returns = leveraged_returns.clip(lower=-0.9)
        return leveraged_returns
    
    def calculate_correlation_weights(self, returns_data: Dict) -> Dict:
        """Calculate correlation-based weights for short positions"""
        # Calculate correlation matrix for available assets
        common_dates = None
        for symbol, returns in returns_data.items():
            if common_dates is None:
                common_dates = returns.index
            else:
                common_dates = common_dates.intersection(returns.index)
        
        if len(common_dates) < 10:
            print("Insufficient data for correlation analysis, using equal weights")
            return {}
        
        # Create correlation DataFrame
        correlation_df = pd.DataFrame()
        for symbol, returns in returns_data.items():
            correlation_df[symbol] = returns.reindex(common_dates).fillna(0)
        
        correlation_matrix = correlation_df.corr()
        
        # Calculate average correlation for each asset (excluding self-correlation)
        avg_correlations = {}
        for symbol in correlation_matrix.columns:
            other_correlations = correlation_matrix[symbol].drop(symbol)
            avg_correlations[symbol] = abs(other_correlations).mean()
        
        return avg_correlations, correlation_matrix

    def calculate_portfolio_weights(self, strategy: str = "correlation_weighted") -> Dict:
        """Calculate portfolio weights based on correlation and strategy"""
        weights = {}
        
        if strategy == "correlation_weighted":
            # First get returns data for correlation analysis
            returns_data = self.calculate_returns(self.price_data)
            
            # Long positions: 70% HYPE, 30% BTC (fixed allocation)
            weights['HYPE/USDT'] = 0.7
            weights['BTC/USDT'] = 0.3
            
            # Get short assets
            short_assets = [k for k, v in self.portfolio_config.items() if v['position'] == 'short']
            
            if len(short_assets) > 0:
                # Calculate correlation weights for short positions
                avg_correlations, correlation_matrix = self.calculate_correlation_weights(returns_data)
                
                if avg_correlations:
                    # Filter to short assets only
                    short_correlations = {k: avg_correlations.get(k, 0.5) for k in short_assets if k in avg_correlations}
                    
                    if short_correlations:
                        # Higher correlation = higher weight (we want to short more correlated assets)
                        total_correlation = sum(short_correlations.values())
                        short_allocation = 0.6  # 60% notional short
                        
                        for symbol in short_assets:
                            if symbol in short_correlations:
                                corr_weight = short_correlations[symbol] / total_correlation
                                weights[symbol] = corr_weight * short_allocation
                            else:
                                weights[symbol] = 0.05  # minimal weight for missing data
                        
                        print(f"\nCorrelation-based Short Allocation (60% notional):")
                        for symbol, weight in weights.items():
                            if symbol in short_assets:
                                avg_corr = short_correlations.get(symbol, 0)
                                print(f"{symbol}: {weight:.1%} (avg correlation: {avg_corr:.3f})")
                    else:
                        # Fallback to equal weights
                        equal_weight = 0.6 / len(short_assets)
                        for symbol in short_assets:
                            weights[symbol] = equal_weight
                else:
                    # Fallback to equal weights
                    equal_weight = 0.6 / len(short_assets)
                    for symbol in short_assets:
                        weights[symbol] = equal_weight
                        
        elif strategy == "market_cap_weighted":
            # Pure market cap weighting
            total_market_cap = sum(self.market_cap_data.values())
            for symbol in self.portfolio_config.keys():
                market_cap = self.market_cap_data.get(symbol, 1)
                weights[symbol] = market_cap / total_market_cap
                
        return weights
    
    def run_backtest(self, start_date: str, end_date: str, strategy: str = "70_30_split") -> Dict:
        """Run the portfolio backtest"""
        print(f"Running backtest from {start_date} to {end_date}")
        print(f"Strategy: {strategy}")
        
        # Fetch price data
        self.price_data = self.fetch_price_data(start_date, end_date)
        
        if not self.price_data:
            print("No price data available for backtesting")
            return {}
        
        # Calculate portfolio weights based on strategy
        portfolio_weights = self.calculate_portfolio_weights(strategy)
        
        # Filter weights to only include assets with available data
        available_weights = {k: v for k, v in portfolio_weights.items() if k in self.price_data}
        
        # Renormalize weights if some assets are missing
        if len(available_weights) < len(portfolio_weights):
            print(f"\nWarning: {len(portfolio_weights) - len(available_weights)} assets missing data, renormalizing weights...")
            total_available_weight = sum(available_weights.values())
            if total_available_weight > 0:
                available_weights = {k: v/total_available_weight for k, v in available_weights.items()}
        
        portfolio_weights = available_weights
        
        print("\nPortfolio Allocation (Available Assets Only):")
        for symbol, weight in portfolio_weights.items():
            position = self.portfolio_config[symbol]['position']
            leverage = self.portfolio_config[symbol]['leverage']
            market_cap = self.market_cap_data.get(symbol, 'N/A')
            print(f"{symbol}: {weight:.1%} ({position} {leverage}x) - Market Cap: ${market_cap}B")
        
        # Calculate returns
        returns_data = self.calculate_returns(self.price_data)
        
        # Align all return series to same dates
        common_dates = None
        for symbol, returns in returns_data.items():
            if common_dates is None:
                common_dates = returns.index
            else:
                common_dates = common_dates.intersection(returns.index)
        
        if len(common_dates) == 0:
            print("No common dates found across assets")
            return {}
        
        # Create portfolio returns
        portfolio_returns = pd.Series(0.0, index=common_dates)
        
        for symbol, config in self.portfolio_config.items():
            if symbol in returns_data and symbol in portfolio_weights:
                asset_returns = returns_data[symbol].reindex(common_dates).fillna(0)
                leveraged_returns = self.simulate_leveraged_position(
                    asset_returns, 
                    config['leverage'], 
                    config['position']
                )
                weighted_returns = leveraged_returns * portfolio_weights[symbol]
                portfolio_returns = portfolio_returns.add(weighted_returns, fill_value=0)
                
        # Calculate cumulative returns and portfolio value
        cumulative_returns = (1 + portfolio_returns).cumprod()
        portfolio_value = self.initial_capital * cumulative_returns
        
        # Calculate performance metrics
        total_return = (portfolio_value.iloc[-1] / self.initial_capital - 1) * 100
        annual_return = ((portfolio_value.iloc[-1] / self.initial_capital) ** (365 / len(portfolio_returns)) - 1) * 100
        volatility = portfolio_returns.std() * np.sqrt(252) * 100
        sharpe_ratio = (annual_return / 100) / (volatility / 100) if volatility > 0 else 0
        max_drawdown = ((portfolio_value / portfolio_value.expanding().max()) - 1).min() * 100
        
        self.results = {
            'portfolio_returns': portfolio_returns,
            'portfolio_value': portfolio_value,
            'cumulative_returns': cumulative_returns,
            'total_return': total_return,
            'annual_return': annual_return,
            'volatility': volatility,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'start_date': start_date,
            'end_date': end_date
        }
        
        return self.results
    
    def plot_correlation_matrix(self):
        """Plot correlation matrix of returns"""
        if not self.price_data:
            print("No price data available for correlation analysis.")
            return
            
        # Calculate returns for correlation analysis
        returns_data = self.calculate_returns(self.price_data)
        
        # Create DataFrame with returns aligned to common dates
        common_dates = None
        for symbol, returns in returns_data.items():
            if common_dates is None:
                common_dates = returns.index
            else:
                common_dates = common_dates.intersection(returns.index)
        
        # Create correlation DataFrame
        correlation_df = pd.DataFrame()
        for symbol, returns in returns_data.items():
            correlation_df[symbol.replace('/USDT', '')] = returns.reindex(common_dates).fillna(0)
        
        # Calculate correlation matrix
        correlation_matrix = correlation_df.corr()
        
        # Plot correlation heatmap
        plt.figure(figsize=(12, 10))
        mask = np.triu(np.ones_like(correlation_matrix, dtype=bool))
        sns.heatmap(correlation_matrix, 
                   mask=mask,
                   annot=True, 
                   cmap='RdBu_r', 
                   center=0,
                   square=True,
                   fmt='.2f',
                   cbar_kws={"shrink": .8})
        plt.title('Cryptocurrency Returns Correlation Matrix', fontsize=16, pad=20)
        plt.tight_layout()
        plt.show()
        
        # Print correlation insights
        print("\n" + "="*60)
        print("CORRELATION ANALYSIS")
        print("="*60)
        
        # Find highest correlations (excluding self-correlation)
        correlation_values = []
        for i in range(len(correlation_matrix.columns)):
            for j in range(i+1, len(correlation_matrix.columns)):
                correlation_values.append((
                    correlation_matrix.columns[i],
                    correlation_matrix.columns[j],
                    correlation_matrix.iloc[i, j]
                ))
        
        # Sort by correlation strength
        correlation_values.sort(key=lambda x: abs(x[2]), reverse=True)
        
        print("Highest Correlations:")
        for coin1, coin2, corr in correlation_values[:5]:
            print(f"{coin1} - {coin2}: {corr:.3f}")
            
        print("\nLowest Correlations:")
        for coin1, coin2, corr in correlation_values[-5:]:
            print(f"{coin1} - {coin2}: {corr:.3f}")
        
        return correlation_matrix

    def plot_results(self):
        """Plot backtest results"""
        if not self.results:
            print("No results to plot. Run backtest first.")
            return
            
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
        
        # Portfolio value over time
        ax1.plot(self.results['portfolio_value'].index, self.results['portfolio_value'])
        ax1.set_title('Portfolio Value Over Time')
        ax1.set_ylabel('Portfolio Value ($)')
        ax1.grid(True)
        
        # Daily returns distribution
        ax2.hist(self.results['portfolio_returns'] * 100, bins=50, alpha=0.7)
        ax2.set_title('Daily Returns Distribution')
        ax2.set_xlabel('Daily Return (%)')
        ax2.set_ylabel('Frequency')
        ax2.grid(True)
        
        # Cumulative returns
        ax3.plot(self.results['cumulative_returns'].index, (self.results['cumulative_returns'] - 1) * 100)
        ax3.set_title('Cumulative Returns')
        ax3.set_ylabel('Cumulative Return (%)')
        ax3.grid(True)
        
        # Drawdown
        drawdown = ((self.results['portfolio_value'] / self.results['portfolio_value'].expanding().max()) - 1) * 100
        ax4.fill_between(drawdown.index, drawdown, 0, alpha=0.3, color='red')
        ax4.set_title('Drawdown')
        ax4.set_ylabel('Drawdown (%)')
        ax4.grid(True)
        
        plt.tight_layout()
        plt.show()
    
    def print_summary(self):
        """Print backtest summary"""
        if not self.results:
            print("No results available. Run backtest first.")
            return
            
        print("\n" + "="*50)
        print("CRYPTO PORTFOLIO BACKTEST RESULTS")
        print("="*50)
        print(f"Period: {self.results['start_date']} to {self.results['end_date']}")
        print(f"Initial Capital: ${self.initial_capital:,.2f}")
        print(f"Final Portfolio Value: ${self.results['portfolio_value'].iloc[-1]:,.2f}")
        print(f"Total Return: {self.results['total_return']:.2f}%")
        print(f"Annualized Return: {self.results['annual_return']:.2f}%")
        print(f"Volatility: {self.results['volatility']:.2f}%")
        print(f"Sharpe Ratio: {self.results['sharpe_ratio']:.2f}")
        print(f"Maximum Drawdown: {self.results['max_drawdown']:.2f}%")
        print("="*50)

if __name__ == "__main__":
    # Initialize backtest
    backtest = CryptoPortfolioBacktest(initial_capital=100000)
    
    # Set date range (last 6 months)
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=180)).strftime('%Y-%m-%d')
    
    print("Running backtests with different strategies:")
    print("=" * 60)
    
    # Run backtest with correlation-weighted strategy
    print("\n1. 70% HYPE / 30% BTC Strategy (with correlation weighted shorts)")
    results1 = backtest.run_backtest(start_date, end_date, strategy="correlation_weighted")
    
    if results1:
        backtest.print_summary()
        
    # Run backtest with pure market cap weighting
    print("\n2. Pure Market Cap Weighted Strategy")
    backtest2 = CryptoPortfolioBacktest(initial_capital=100000)
    results2 = backtest2.run_backtest(start_date, end_date, strategy="market_cap_weighted")
    
    if results2:
        backtest2.print_summary()
        
    # Generate correlation matrix analysis
    print("\n" + "="*60)
    print("GENERATING CORRELATION ANALYSIS")
    print("="*60)
    
    if results1:
        correlation_matrix = backtest.plot_correlation_matrix()
        
    # Plot results if available
    if results1:
        backtest.plot_results()
    elif results2:
        backtest2.plot_results()
    else:
        print("No backtests succeeded - insufficient data")