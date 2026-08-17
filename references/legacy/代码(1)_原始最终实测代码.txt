# 股票策略模版
# 初始化函数,全局只运行一次
import pandas as pd
import numpy as np
from scipy import stats

# 定义全局股票池变量
# 注意：这些列表的顺序是按排名从高到低排列的，这是关键假设
zhiliang = ['300896.SZ', '600519.SH', '688506.SH', '601838.SH', '300059.SZ', '000568.SZ', '600036.SH', '601939.SH', '600919.SH', '600926.SH', '000858.SZ', '601009.SH', '002142.SZ', '300628.SZ', '300394.SZ', '600809.SH', '300033.SZ', '300832.SZ', '600938.SH', '600161.SH', '600900.SH', '600025.SH', '002027.SZ', '603369.SH', '300502.SZ', '000792.SZ', '300442.SZ', '688008.SH', '300760.SZ', '000596.SZ', '002304.SZ', '600436.SH', '002001.SZ', '300408.SZ', '605117.SH', '688041.SH', '603259.SH', '603288.SH', '601100.SH', '601919.SH', '603195.SH', '600886.SH', '000661.SZ', '605499.SH', '600276.SH', '300308.SZ', '601088.SH', '000408.SZ', '000975.SZ', '688111.SH']
dongliang = ['300502.SZ', '002938.SZ', '688303.SH', '300308.SZ', '000617.SZ', '600111.SH', '600438.SH', '002916.SZ', '601138.SH', '603296.SH', '603259.SH', '600183.SH', '600760.SH', '600010.SH', '002466.SZ', '300394.SZ', '002459.SZ', '300347.SZ', '002074.SZ', '002463.SZ', '600570.SH', '300442.SZ', '000768.SZ', '002460.SZ', '002475.SZ', '002709.SZ', '002180.SZ', '000977.SZ', '600588.SH', '300033.SZ', '002129.SZ', '300274.SZ', '600104.SH', '601865.SH', '300759.SZ', '600016.SH', '300059.SZ', '601100.SH', '600276.SH', '601360.SH', '600176.SH', '300750.SZ', '601012.SH', '600515.SH', '600893.SH', '600309.SH', '688111.SH', '002736.SZ', '002600.SZ', '000792.SZ']
hongli = ['601919.SH', '601872.SH', '601225.SH', '601318.SH', '000651.SZ', '601898.SH', '601390.SH', '002304.SZ', '601818.SH', '600027.SH', '600188.SH', '601088.SH', '600900.SH', '600066.SH', '001979.SZ', '600023.SH', '000895.SZ', '300628.SZ', '000596.SZ', '000568.SZ', '600000.SH', '601857.SH', '600489.SH', '601669.SH', '600048.SH', '605117.SH', '600938.SH', '600028.SH', '300122.SZ', '600015.SH', '600039.SH', '002601.SZ', '000001.SZ', '000333.SZ', '601169.SH', '000858.SZ', '601668.SH', '600803.SH', '601229.SH', '001965.SZ', '600036.SH', '600919.SH', '600989.SH', '600219.SH', '601825.SH', '600887.SH', '601166.SH', '601916.SH', '000157.SZ', '600026.SH']
jiazhi = ['601390.SH', '601669.SH', '600015.SH', '601169.SH', '601919.SH', '601117.SH', '000001.SZ', '600795.SH', '601658.SH', '601898.SH', '601318.SH', '601601.SH', '601857.SH', '601618.SH', '600028.SH', '600027.SH', '600023.SH', '600741.SH', '601319.SH', '600050.SH', '001979.SZ', '601877.SH', '002142.SZ', '601800.SH', '600011.SH', '601288.SH', '600089.SH', '601600.SH', '600219.SH', '601699.SH', '601988.SH', '601868.SH', '601825.SH', '600346.SH', '000338.SZ', '600926.SH', '600585.SH', '600019.SH', '601668.SH', '600919.SH', '000708.SZ', '600036.SH', '601336.SH', '601398.SH', '601225.SH', '601872.SH', '600188.SH', '600233.SH', '000983.SZ', '600026.SH']
dibodong = ['601398.SH', '600926.SH', '601009.SH', '601607.SH', '600332.SH', '601186.SH', '601066.SH', '600085.SH', '000776.SZ', '601916.SH', '000538.SZ', '600016.SH', '000001.SZ', '600519.SH', '600089.SH', '601618.SH', '600025.SH', '601878.SH', '002304.SZ', '601669.SH', '002252.SZ', '600958.SH', '600030.SH', '600436.SH', '601868.SH', '601288.SH', '000858.SZ', '300999.SZ', '601006.SH', '600900.SH', '600009.SH', '601211.SH', '601901.SH', '601377.SH', '600028.SH', '000166.SZ', '600018.SH', '600918.SH', '600061.SH', '601668.SH', '000800.SZ', '601390.SH', '000792.SZ', '000725.SZ', '002736.SZ', '601318.SH', '601628.SH', '601688.SH', '600999.SH', '600905.SH']


def init(context):
    # 设置基准收益：沪深300指数
    set_benchmark('000300.SH')
    # 打印日志
    log.info('策略开始运行,初始化函数全局只运行一次')
    # 设置股票每笔交易的手续费为万分之二(手续费在买卖成交后扣除,不包括税费,税费在卖出成交后扣除)
    set_commission(PerShare(type='stock',cost=0.0002))
    # 设置股票交易双边滑点0.5%,表示买入价为实际价格乘1.0025,卖出价为实际价格乘0.9975
    set_slippage(PriceSlippage(0.005))
    # 设置日级最大成交比例25%,分钟级最大成交比例50%
    # 日频运行时，下单数量超过当天真实成交量25%,则全部不成交
    # 分钟频运行时，下单数量超过当前分钟真实成交量50%,则全部不成交
    set_volume_limit(0.25,0.5)
    # 回测区间、初始资金、运行频率请在右上方设置
    context.n = 50  # 第一轮筛选的目标股票池数量（用于从各风格池中选取）
    # context.trade_date = range(1, 13, 1)  # 调仓月份
    run_weekly(trade, date_rule=1)  # 每月第一个交易日调仓
    # context.stock_list 将在 before_trading 或 trade 函数中动态生成，不再是固定沪深300

    # 添加稳定性指标计算所需的历史数据存储
    context.history_data = {}  # 存储每只股票的历史数据
    context.history_length = 252 * 2  # 使用2年的历史数据（约504个交易日）
    context.market_sentiment = {}  # 存储市场情绪状态
    context.transition_observation_window = 5 # STAI 因子：情绪转折后观察的交易日窗口

# 每日开盘前9:00被调用一次,用于储存自定义参数、全局变量,执行盘前选股等
def before_trading(context):
    # 获取当前回测日期
    current_date = context.now.strftime('%Y-%m-%d')
    
    # 计算市场情绪状态
    calc_market_sentiment(context, current_date)
    
    # 根据市场情绪动态确定股票池并更新历史数据
    # 这里我们只更新一个总的股票池，具体选股逻辑在 trade 函数中根据情绪进行
    # 将所有可能的股票池合并，以确保所有相关股票的历史数据都得到更新
    all_known_stocks = list(set(zhiliang + dongliang + hongli + jiazhi + dibodong))
    context.stock_list = all_known_stocks # 更新 context.stock_list 用于 update_stock_history
    update_stock_history(context)
    
    # 打印日期
    log.info(f'{current_date} 盘前运行 - 已更新股票历史数据和市场情绪')

# 计算市场情绪状态
def calc_market_sentiment(context, current_date):
    # 获取沪深300指数数据
    index_symbol = '000300.SH'
    end_date = pd.to_datetime(current_date)- pd.DateOffset(days=1)
    start_date = end_date - pd.DateOffset(days=context.history_length)
    
    # 获取指数历史数据
    index_data = get_price(index_symbol, start_date, end_date, '1d', ['close', 'volume'])
    
    if index_data is None or len(index_data) < 20:
        log.info(f"无法获取足够的指数数据来计算市场情绪: {current_date}")
        context.market_sentiment[current_date] = 0  # 默认中性
        return
    
    # --- 计算市场情绪指标 ---
    
    # 1. 短期波动率 (20日波动率)
    returns = index_data['close'].pct_change().dropna()
    if len(returns) < 20:
        log.info(f"收益率数据不足20天，无法计算波动率。")
        volatility = 0.0 # 默认值，或者用 NaN，但0.0更安全
    else:
        volatility_series = returns.rolling(20).std()
        volatility = volatility_series.iloc[-1] if not volatility_series.empty else np.nan
        if pd.isna(volatility):
            log.info(f"波动率计算结果为NaN，将使用默认值0.0。")
            volatility = 0.0
    
    # 2. 成交量变化 (5日平均成交量 vs 20日平均成交量)
    volume_ma5_series = index_data['volume'].rolling(5).mean()
    volume_ma20_series = index_data['volume'].rolling(20).mean()

    volume_ma5 = volume_ma5_series.iloc[-1] if not volume_ma5_series.empty else np.nan
    volume_ma20 = volume_ma20_series.iloc[-1] if not volume_ma20_series.empty else np.nan
    
    volume_ratio = 0.0 # 默认值
    if pd.notna(volume_ma5) and pd.notna(volume_ma20) and volume_ma20 != 0:
        volume_ratio = (volume_ma5 / volume_ma20) - 1
    else:
        log.info(f"成交量均值计算结果为NaN或0，将使用默认成交量比率0.0。")

    # 3. 相对强弱指标 (14日RSI)
    delta = index_data['close'].diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    avg_gain_series = gain.rolling(14).mean()
    avg_loss_series = loss.rolling(14).mean()
    
    avg_gain = avg_gain_series.iloc[-1] if not avg_gain_series.empty else np.nan
    avg_loss = avg_loss_series.iloc[-1] if not avg_loss_series.empty else np.nan

    rsi = 0.0 # 默认RSI为0.0
    if pd.notna(avg_gain) and pd.notna(avg_loss):
        if avg_loss != 0:
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
        else:
            rsi = 100.0
    else:
        log.info(f"RSI计算结果为NaN，将使用默认RSI值0.0。")
    
    # 合成市场情绪指标
    sentiment_score = 0.4 * (1 - volatility) + 0.3 * volume_ratio + 0.3 * (rsi / 100)
    
    # 分类市场情绪状态
    sentiment = 0 
    if sentiment_score < -0.5:
        sentiment = -2  # 极度恐慌
    elif sentiment_score < -0.2:
        sentiment = -1  # 恐慌
    elif sentiment_score < 0.2:
        sentiment = 0   # 中性
    elif sentiment_score < 0.5:
        sentiment = 1   # 乐观
    else:
        sentiment = 2   # 极度乐观
    
    context.market_sentiment[current_date] = sentiment
    log.info(f"市场情绪状态: {sentiment} (得分: {sentiment_score:.4f})")

# 更新股票历史数据
def update_stock_history(context):
    current_date = context.now
    end_date = current_date
    start_date = current_date - pd.DateOffset(days=context.history_length)
    
    # 获取沪深300指数作为基准
    benchmark_data = get_price('000300.SH', start_date, end_date, '1d', ['close'])
    if benchmark_data is None or benchmark_data.empty:
        log.info("无法获取基准指数历史数据，超额收益将无法计算。")
        benchmark_returns = pd.Series() # 空Series
    else:
        benchmark_data.index = benchmark_data.index.strftime('%Y-%m-%d')
        benchmark_returns = benchmark_data['close'].pct_change().dropna()

    for symbol in context.stock_list: # 遍历 context.stock_list (所有预定义的股票池的并集)
        prices = get_price(symbol, start_date, end_date, '1d', ['close'])
        
        if prices is None or len(prices) < 20: 
            continue 
        
        prices.index = prices.index.strftime('%Y-%m-%d') 
        stock_returns = prices['close'].pct_change().dropna()
        
        # 对齐数据
        aligned_dates = stock_returns.index.intersection(benchmark_returns.index)
        stock_returns_aligned = stock_returns.loc[aligned_dates]
        benchmark_returns_aligned = benchmark_returns.loc[aligned_dates]
        
        # 计算超额收益
        excess_returns = stock_returns_aligned - benchmark_returns_aligned
        
        # 存储数据
        context.history_data[symbol] = {
            'excess_returns': excess_returns,
            'dates': aligned_dates 
        }

# 情绪转换适应性指标 (STAI)
def stocks_stai(context, bar_dict):
    stai_values = []
    
    # 确保有足够的历史情绪数据来判断转折
    if len(context.market_sentiment) < (context.transition_observation_window + 1):
        log.info(f"市场情绪数据不足 {context.transition_observation_window + 1} 天，无法计算STAI。")
        return None

    market_sentiments_series = pd.Series(context.market_sentiment)
    market_sentiments_series.index = pd.to_datetime(market_sentiments_series.index)
    market_sentiments_series = market_sentiments_series.sort_index()

    for symbol in context.stock_list: # 遍历 context.stock_list，因为每个因子都需要对所有可能的股票进行评估
        if symbol not in context.history_data or len(context.history_data[symbol]['excess_returns']) < (context.transition_observation_window + 1):
            continue
        
        excess_returns_series = context.history_data[symbol]['excess_returns']
        excess_returns_series.index = pd.to_datetime(excess_returns_series.index)
        excess_returns_series = excess_returns_series.sort_index()

        all_transition_post_returns = [] 

        for i in range(1, len(market_sentiments_series)):
            prev_sentiment = market_sentiments_series.iloc[i-1]
            current_day_sentiment = market_sentiments_series.iloc[i]
            current_day_date = market_sentiments_series.index[i]
            
            if prev_sentiment != current_day_sentiment:
                future_dates_in_window = excess_returns_series.loc[
                    excess_returns_series.index > current_day_date
                ].head(context.transition_observation_window).index
                
                if not future_dates_in_window.empty:
                    avg_future_excess_return = excess_returns_series.loc[future_dates_in_window].mean()
                    
                    if not pd.isna(avg_future_excess_return):
                        all_transition_post_returns.append(avg_future_excess_return)
        
        stai = 0
        if len(all_transition_post_returns) > 0:
            stai = np.mean(all_transition_post_returns) 
        
        stai_values.append({'symbol': symbol, 'stai': stai})
    
    if not stai_values:
        log.info("未计算任何股票的情绪转换适应性指标 (STAI)。")
        return None
        
    stai_df = pd.DataFrame(stai_values)
    # 不在这里进行head(50)和排序，因为这是 MSA 的一个子因子，MSA会做最终的合并和排序
    return stai_df [['symbol', 'stai']]

# 稳定性指标 (SI)
def stocks_si(context, bar_dict):
    si_values = []
    
    # 检查是否有足够的市场情绪种类来计算稳定性
    distinct_sentiments = set(context.market_sentiment.values())
    if len(distinct_sentiments) < 2:
        log.info("市场情绪种类不足2种，无法计算稳定性指标 (SI)。SI因子将返回空。")
        return None # 返回 None，明确表示该因子当前无法计算

    for symbol in context.stock_list: # 遍历 context.stock_list
        if symbol not in context.history_data or len(context.history_data[symbol]['excess_returns']) < 5:
            continue 

        excess_returns = context.history_data[symbol]['excess_returns'].copy() # 使用副本避免修改原始数据
        excess_returns.index = pd.to_datetime(excess_returns.index) # 确保索引是datetime
        
        sentiment_returns = {} 
        
        for date_str, sentiment_val in context.market_sentiment.items():
            current_date_dt = pd.to_datetime(date_str)
            if current_date_dt in excess_returns.index:
                if sentiment_val not in sentiment_returns:
                    sentiment_returns[sentiment_val] = []
                sentiment_returns[sentiment_val].append(excess_returns[current_date_dt])
        
        sentiment_means = []
        for sentiment_val in sentiment_returns:
            if len(sentiment_returns[sentiment_val]) > 0:
                sentiment_means.append(np.mean(sentiment_returns[sentiment_val]))
        
        si = 0
        if len(sentiment_means) >= 2: 
            std_dev = np.std(sentiment_means)
            si = 1 / std_dev if std_dev > 0 else 1e9 # 标准差为0时，SI设为一个非常大的值
        else:
            si = 0 
            
        si_values.append({'symbol': symbol, 'si': si})
    
    if not si_values:
        log.info("未计算任何股票的稳定性指标 (SI)。")
        return None
        
    si_df = pd.DataFrame(si_values)
    return si_df[['symbol', 'si']]

# 环境适应性指标 (EAI)
def stocks_eai(context, bar_dict):
    last_date = context.now.strftime('%Y-%m-%d')

    if last_date not in context.market_sentiment:
        log.info(f"当前日期 {last_date} 无市场情绪数据，无法计算EAI。")
        return None

    current_sentiment = context.market_sentiment[last_date]
    
    eai_values = []

    for symbol in context.stock_list: # 遍历 context.stock_list
        if symbol not in context.history_data or len(context.history_data[symbol]['excess_returns']) < 5:
            continue

        excess_returns = context.history_data[symbol]['excess_returns']
        
        current_sentiment_matching_returns = []
        for date_str, sentiment_val in context.market_sentiment.items():
            if sentiment_val == current_sentiment and date_str in excess_returns.index:
                current_sentiment_matching_returns.append(excess_returns[date_str])
        
        eai = 0
        if len(current_sentiment_matching_returns) > 0:
            eai = np.mean(current_sentiment_matching_returns)
        
        eai_values.append({'symbol': symbol, 'eai': eai})

    if not eai_values:
        log.info("未计算任何股票的环境适应性指标 (EAI)。")
        return None
        
    eai_df = pd.DataFrame(eai_values)
    return eai_df[['symbol', 'eai']]

# 交易执行函数
def trade(context, bar_dict):
    current_date_str = context.now.strftime('%Y-%m-%d')

    # 1. 获取当前市场情绪状态
    if current_date_str not in context.market_sentiment:
        log.info(f"当前日期 {current_date_str} 无市场情绪数据，无法进行动态权重调整和股票池筛选，跳过交易。")
        return

    current_sentiment_value = context.market_sentiment[current_date_str]
    log.info(f"当前市场情绪状态: {current_sentiment_value}")

    # --- 市场情绪决定第一轮股票池 ---
    first_round_pool = []
    total_stocks_for_first_round = 50 # 第一轮筛选的目标股票数量

    if current_sentiment_value < 0: # 防御型策略
        log.info("市场情绪 < 0: 采取防御型策略。")
        num_dibodong = int(total_stocks_for_first_round * 0.30) # 低波动 30%
        num_hongli = int(total_stocks_for_first_round * 0.40)   # 红利 40%
        num_jiazhi = int(total_stocks_for_first_round * 0.30)   # 价值 30%
        
        first_round_pool.extend(dibodong[:num_dibodong])
        first_round_pool.extend(hongli[:num_hongli])
        first_round_pool.extend(jiazhi[:num_jiazhi])
    elif current_sentiment_value == 0: # 平衡型策略
        log.info("市场情绪 = 0: 采取平衡型策略。")
        num_zhiliang = int(total_stocks_for_first_round * 0.50) # 质量 50%
        num_dibodong = int(total_stocks_for_first_round * 0.30) # 低波动 30%
        num_jiazhi = int(total_stocks_for_first_round * 0.20)   # 价值 20%

        first_round_pool.extend(zhiliang[:num_zhiliang])
        first_round_pool.extend(dibodong[:num_dibodong])
        first_round_pool.extend(jiazhi[:num_jiazhi])
    else: # current_sentiment_value > 0 (进攻型策略)
        log.info("市场情绪 > 0: 采取进攻型策略。")
        num_dongliang = int(total_stocks_for_first_round * 0.45) # 动量 45%
        num_zhiliang = int(total_stocks_for_first_round * 0.55)   # 质量 55%

        first_round_pool.extend(dongliang[:num_dongliang])
        first_round_pool.extend(zhiliang[:num_zhiliang])
    
    # 去重并更新 context.stock_list 为第一轮筛选后的股票池
    context.stock_list = list(set(first_round_pool)) 
    log.info(f"第一轮筛选后股票池数量: {len(context.stock_list)}")
    if not context.stock_list:
        log.info("第一轮筛选后股票池为空，跳过交易。")
        return

    # 2. 调用三个子因子函数获取各自的股票得分
    # 确保这些因子函数现在是针对 context.stock_list 中的股票进行计算
    si_df = stocks_si(context, bar_dict)
    eai_df = stocks_eai(context, bar_dict)
    stai_df = stocks_stai(context, bar_dict)

    # 初始化所有因子的DataFrame，以确保即使某个因子为None也能合并
    all_factors_df = pd.DataFrame({'symbol': context.stock_list})
    
    # 3. 合并所有因子的DataFrame
    if si_df is not None:
        all_factors_df = pd.merge(all_factors_df, si_df, on='symbol', how='left')
    else:
        all_factors_df['si'] = np.nan # 用 NaN 填充，表示该因子数据缺失

    if eai_df is not None:
        all_factors_df = pd.merge(all_factors_df, eai_df, on='symbol', how='left')
    else:
        all_factors_df['eai'] = np.nan

    if stai_df is not None:
        all_factors_df = pd.merge(all_factors_df, stai_df, on='symbol', how='left')
    else:
        all_factors_df['stai'] = np.nan

    # 检查是否有任何有效因子数据，如果都没有，则无法进行选股
    # 至少要有一列不是完全NaN
    if all_factors_df[['si', 'eai', 'stai']].isnull().all().all() or all_factors_df.empty:
        log.info("所有子因子数据都为空或合并后无有效股票数据，无法计算MSA得分，跳过交易。")
        return
        
    def min_max_scale(series):
        min_val = series.min()
        max_val = series.max()
        if max_val == min_val:
            # 如果所有值都相同，标准化为0.5，表示中性
            return pd.Series([0.5] * len(series), index=series.index)
        return (series - min_val) / (max_val - min_val)

    # 仅对存在非NaN值的列进行标准化
    # 如果一列全是NaN，则其标准化列也应为NaN，但在MSA得分计算前会处理
    if not all_factors_df['si'].isnull().all():
        all_factors_df['si_scaled'] = min_max_scale(all_factors_df['si'])
    else:
        all_factors_df['si_scaled'] = np.nan # 明确标记为NaN，以便后续权重调整
        
    if not all_factors_df['eai'].isnull().all():
        all_factors_df['eai_scaled'] = min_max_scale(all_factors_df['eai'])
    else:
        all_factors_df['eai_scaled'] = np.nan
        
    if not all_factors_df['stai'].isnull().all():
        all_factors_df['stai_scaled'] = min_max_scale(all_factors_df['stai'])
    else:
        all_factors_df['stai_scaled'] = np.nan


    # 4. 动态权重调整
    w1, w2, w3 = 0, 0, 0 
    is_stable_sentiment = False
    if len(context.market_sentiment) >= 5: 
        sorted_dates = sorted(context.market_sentiment.keys())
        recent_sentiments_history = [context.market_sentiment[d] for d in sorted_dates[-5:]]
        if all(s == current_sentiment_value for s in recent_sentiments_history): 
            is_stable_sentiment = True

    # 初始权重
    base_w1, base_w2, base_w3 = 0, 0, 0

    if abs(current_sentiment_value) <= 0.5:
        base_w1, base_w2, base_w3 = 0.2, 0.3, 0.5  # 侧重STAI
        log.info(f"MSA权重：市场处于【情绪转换期】（情绪值={current_sentiment_value}），初始权重：SI={base_w1}, EAI={base_w2}, STAI={base_w3}")
    elif current_sentiment_value in [-2, 2] and is_stable_sentiment: 
        base_w1, base_w2, base_w3 = 0.2, 0.6, 0.2  # 侧重EAI
        log.info(f"MSA权重：市场处于【情绪明确期】（情绪值={current_sentiment_value}, 稳定），初始权重：SI={base_w1}, EAI={base_w2}, STAI={base_w3}")
    else:
        base_w1, base_w2, base_w3 = 0.4, 0.3, 0.3  # 侧重SI
        log.info(f"MSA权重：市场处于【默认期】（情绪值={current_sentiment_value}, 不稳定），初始权重：SI={base_w1}, EAI={base_w2}, STAI={base_w3}")

    # 根据因子是否可用（即其DataFrame是否为None），动态调整权重
    active_weights = {}
    if si_df is not None:
        active_weights['si'] = base_w1
    if eai_df is not None:
        active_weights['eai'] = base_w2
    if stai_df is not None:
        active_weights['stai'] = base_w3

    total_active_weight = sum(active_weights.values())

    # 如果所有因子都不可用，则无法计算MSA得分，跳过
    if total_active_weight == 0:
        log.info("没有可用MSA子因子，无法计算MSA得分。跳过交易。")
        return

    # 重新分配权重，使其总和为1
    w1 = active_weights.get('si', 0) / total_active_weight
    w2 = active_weights.get('eai', 0) / total_active_weight
    w3 = active_weights.get('stai', 0) / total_active_weight
    
    log.info(f"MSA权重：最终动态权重：SI={w1:.2f}, EAI={w2:.2f}, STAI={w3:.2f}")

    # 5. 计算综合MSA得分
    # 对于scaled值为NaN的，乘上权重后仍为NaN，需要fillna(0)确保计算
    all_factors_df['msa_score'] = (
        w1 * all_factors_df['si_scaled'].fillna(0.5) + # 如果因子不可用，标准化值被设为NaN，这里填充0.5作为中性处理
        w2 * all_factors_df['eai_scaled'].fillna(0.5) +
        w3 * all_factors_df['stai_scaled'].fillna(0.5)
    )

    # 6. 从第一轮筛选池中，根据MSA得分选取Top 30股票
    target_stock_count = 30 
    # 确保只从 context.stock_list (第一轮筛选后的股票池) 中选择
    final_selection_df = all_factors_df[all_factors_df['symbol'].isin(context.stock_list)].copy()
    
    # 过滤掉 MSA 评分为 NaN 的股票（理论上填充 0.5 后应该不会出现，但作为安全措施）
    final_selection_df = final_selection_df.dropna(subset=['msa_score'])

    if final_selection_df.empty:
        log.info("MSA得分计算后，第一轮筛选池中没有有效股票，跳过交易。")
        return

    final_selection_df = final_selection_df.sort_values(by='msa_score', ascending=False).head(target_stock_count)
    
    stock_list_to_trade = final_selection_df['symbol'].tolist()

    if not stock_list_to_trade:
        log.info("MSA因子选股后未找到符合条件的股票，不进行交易。")
        return

    log.info(f"最终交易组合 MSA 得分最高的 {len(stock_list_to_trade)} 只股票: {stock_list_to_trade[:min(5, len(stock_list_to_trade))]}...") 
    if not final_selection_df.empty:
        log.info(f"最终交易组合 MSA 得分范围: 最大={final_selection_df['msa_score'].max():.4f}, 最小={final_selection_df['msa_score'].min():.4f}")
    else:
        log.info("最终选股列表为空，无法显示得分范围。")

    stock_list = stock_list_to_trade  
    
    # 清仓不在目标股票列表中的持仓
    current_positions = list(context.portfolio.stock_account.positions.keys())
    for stock in current_positions:
        if stock not in stock_list:
            log.info(f"卖出 {stock}，因为它不在当前目标股票列表中。")
            order_target(stock, 0)
            
    # 计算每只目标股票应分配的资金
    if len(stock_list) > 0:
        # 排除当前正在清仓的股票的资金，只考虑可用于新买入和调整的资金
        # 简化处理，直接使用可用现金按目标股票数量等分
        target_cash_per_stock = context.portfolio.stock_account.available_cash / len(stock_list)
        
        for stock in stock_list:
            # 买入或调整仓位，使其尽量接近等权重
            # order_value 会自动处理买入或卖出以达到目标价值
            log.info(f"调整 {stock} 的仓位，使其等权重，目标价值: {target_cash_per_stock:.2f}")
            order_value(stock, target_cash_per_stock)
    else:
        log.info("目标股票列表为空，不进行买入操作。")
            

def after_trading(context):
    # 获取时间
    time = context.now.strftime('%Y-%m-%d %H:%M:%S')
    # 打印时间
    log.info('{} 盘后运行'.format(time))
    log.info('一天结束')