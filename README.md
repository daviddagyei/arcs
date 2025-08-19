# ARCS: Adaptive Regime-Switching Composite Strategy

## Overview

The Adaptive Regime-Switching Composite Strategy (ARCS) is a sophisticated quantitative trading system that dynamically combines momentum and mean reversion strategies based on market regime detection. The strategy utilizes real-time market data from Alpaca Markets to implement an institutional-grade systematic investment approach.

## Key Performance Metrics

- **Annual Return**: 9.57% vs SPY benchmark of 10.80%
- **Sharpe Ratio**: 0.99 vs SPY's 0.61 (62% improvement in risk-adjusted returns)
- **Maximum Drawdown**: -6.13% vs SPY's -25.38% (76% reduction in downside risk)
- **Volatility**: 9.65% vs SPY's 17.74% (46% reduction)
- **Calmar Ratio**: 1.56 vs SPY's 0.43 (263% improvement)

## Strategy Architecture

### 1. Momentum Sleeve
- **Implementation**: EMA crossover system using 50/200-day exponential moving averages
- **Asset**: QQQ (Nasdaq-100 ETF) for technology sector exposure
- **Risk Management**: Volatility targeting at 10% with leverage constraints (max 3x)
- **Position Sizing**: Dynamic based on realized volatility measurements

### 2. Mean Reversion Sleeve
- **Universe**: 25 large-cap stocks with proven mean-reverting characteristics
- **Methodology**: Ornstein-Uhlenbeck process parameter estimation
- **Lookback**: Adaptive half-life calculation for optimal mean reversion windows
- **Volatility Target**: 8% with z-score normalization for position sizing

### 3. Regime Switching Engine
- **Primary Indicator**: SPY realized volatility vs historical average
- **Secondary Indicator**: Bond-equity correlation patterns
- **Allocation Logic**: 
  - Risk-off periods: 70% mean reversion, 30% momentum
  - Risk-on periods: 30% mean reversion, 70% momentum
- **Detection Rate**: 43.9% of periods classified as risk-off during analysis

### 4. Risk Management Framework
- **Portfolio-level**: Volatility targeting with dynamic rebalancing
- **Strategy-level**: Individual sleeve risk budgets and leverage limits
- **Regime Sensitivity**: Adaptive allocation weights based on market conditions

## Project Structure

```
ARCS/
├── ARCS.ipynb              # Main strategy implementation and analysis
├── market_data_loader.py   # Alpaca Markets data interface
└── README.md              # Project documentation
```

## File Descriptions

### ARCS.ipynb
The core Jupyter notebook containing:
- Strategy implementation and backtesting framework
- Performance analysis and risk metrics calculation
- Visualization of strategy performance vs benchmarks
- Regime detection and allocation logic
- Historical analysis and strategy validation

### market_data_loader.py
A comprehensive market data interface providing:
- **MarketDataLoader Class**: Unified API for Alpaca Markets data access
- **Historical Data**: OHLCV data retrieval with configurable intervals
- **Real-time Quotes**: Latest bid/ask and trade information
- **Data Processing**: Timezone handling, column standardization, and caching
- **Error Handling**: Robust retry logic and fallback mechanisms

## Technical Requirements

### Dependencies
```python
# Core libraries
pandas>=1.3.0
numpy>=1.20.0
scipy>=1.7.0
matplotlib>=3.4.0

# Market data
alpaca-trade-api>=2.0.0
python-dotenv>=0.19.0

# Analysis
jupyter>=1.0.0
```

### Environment Setup
Create a `.env` file in the project root with your Alpaca credentials:
```
APCA_API_KEY_ID=your_api_key_here
APCA_API_SECRET_KEY=your_secret_key_here
APCA_API_BASE_URL=https://paper-api.alpaca.markets  # Optional: defaults to paper trading
```

### Installation
1. Clone or download the project files
2. Install required dependencies:
   ```bash
   pip install pandas numpy scipy matplotlib alpaca-trade-api python-dotenv jupyter
   ```
3. Set up your Alpaca API credentials in a `.env` file
4. Open and run the Jupyter notebook:
   ```bash
   jupyter notebook ARCS.ipynb
   ```

## Strategy Components

### Helper Functions
- **estimate_half_life()**: Calculates mean reversion half-life using Ornstein-Uhlenbeck estimation
- **ann_vol()**: Computes annualized volatility with rolling windows
- **zscore()**: Z-score normalization for position sizing
- **sharpe_ratio()**: Risk-adjusted return calculation
- **max_drawdown()**: Maximum peak-to-trough decline measurement

### Core Strategy Functions
- **momentum_sleeve()**: Implements trend-following strategy with volatility targeting
- **mean_reversion_sleeve()**: Executes mean reversion strategy with adaptive lookbacks
- **regime_detection()**: Identifies market regimes using volatility and correlation metrics
- **portfolio_allocation()**: Dynamic weight allocation based on regime classification

## Data Sources

### Primary Data Provider
- **Alpaca Markets**: Real-time and historical market data
- **Coverage**: US equities, ETFs, and major indices
- **Frequency**: Intraday (1min, 5min, 15min, 30min, 1hour) and daily data
- **Quality**: Institutional-grade data with multiple feed sources

### Asset Universe
- **Momentum**: QQQ (Nasdaq-100 ETF)
- **Mean Reversion**: 25 large-cap stocks selected for mean-reverting properties
- **Benchmark**: SPY (S&P 500 ETF)
- **Regime Indicators**: SPY volatility, bond-equity correlations

## Risk Management

### Portfolio Level
- Volatility targeting with dynamic position sizing
- Leverage constraints to prevent excessive risk-taking
- Regime-based allocation adjustments

### Strategy Level
- Individual sleeve risk budgets
- Stop-loss and position limits
- Correlation monitoring between strategies

### Operational Risk
- Data quality checks and validation
- Error handling and graceful degradation
- Performance monitoring and alerting

## Performance Analysis

The strategy demonstrates superior risk-adjusted performance through:
- **Consistent Returns**: Steady performance across different market conditions
- **Volatility Control**: Significant reduction in portfolio volatility
- **Drawdown Management**: Minimal peak-to-trough declines
- **Regime Adaptation**: Dynamic response to changing market environments

## Academic Foundation

The strategy is built on established quantitative finance principles:
- **Momentum**: Documented persistence in asset price trends
- **Mean Reversion**: Statistical tendency for prices to revert to long-term averages
- **Regime Switching**: Recognition that market dynamics change over time
- **Risk Parity**: Balanced risk contribution across strategy components

## Usage Instructions

1. **Setup**: Configure Alpaca API credentials and install dependencies
2. **Data Loading**: Use MarketDataLoader to fetch required market data
3. **Strategy Execution**: Run the ARCS notebook to implement the full strategy
4. **Analysis**: Review performance metrics and visualizations
5. **Customization**: Adjust parameters for different risk profiles or universes

## Limitations and Considerations

- **Data Dependency**: Requires reliable market data feed
- **Transaction Costs**: Not explicitly modeled in current implementation
- **Market Capacity**: Strategy performance may vary with increased asset size
- **Regime Changes**: Model assumptions may not hold during extreme market events

## Future Enhancements

- **Alternative Data**: Integration of sentiment and macroeconomic indicators
- **Machine Learning**: Enhanced regime detection using advanced algorithms
- **Risk Models**: More sophisticated risk factor modeling
- **Execution**: Optimal order placement and transaction cost analysis

## License and Disclaimer

This project is for educational and research purposes. Past performance does not guarantee future results. Trading involves substantial risk and may not be suitable for all investors. Please consult with a qualified financial advisor before implementing any trading strategy.

## Contact and Support

For questions, issues, or contributions, please refer to the project documentation or contact the development team.
