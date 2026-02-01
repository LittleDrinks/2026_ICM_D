```python
# ========== Chart 1: Cumulative Profit with Key Milestones ==========
plt.figure(figsize=(14, 6))

# Main profit curve
plt.fill_between(sim_results['month'], 0, sim_results['cumulative_profit']/1e6, 
                 alpha=0.3, color='green', label='Cumulative Profit')
plt.plot(sim_results['month'], sim_results['cumulative_profit']/1e6, 
         'g-', linewidth=2.5, label='Profit Trajectory')

# Add monthly profit as bars (transparency to show trend)
plt.bar(sim_results['month'], sim_results['profit']/1e6, 
        alpha=0.2, color='darkgreen', label='Monthly Profit', width=0.8)

# Mark major decisions (star signings)
star_decisions = sim_results[sim_results['action'] == 'sign_star']
if len(star_decisions) > 0:
    plt.scatter(star_decisions['month'], star_decisions['cumulative_profit']/1e6, 
                color='red', s=200, marker='*', zorder=5, 
                label='Star Signing Decision', edgecolors='darkred', linewidths=2)

# Add year separators
for year in range(1, int(sim_results['month'].max()//12) + 1):
    plt.axvline(x=year*12, color='gray', linestyle='--', alpha=0.3, linewidth=1)
    if year*12 < sim_results['month'].max():
        plt.text(year*12, plt.ylim()[1]*0.95, f'Year {year+1}', 
                 rotation=90, verticalalignment='top', fontsize=9, alpha=0.6)

# Add breakeven line
plt.axhline(y=0, color='black', linestyle='-', alpha=0.5, linewidth=1.5, label='Breakeven')

# Annotations for key milestones
final_profit = sim_results['cumulative_profit'].iloc[-1]/1e6
plt.annotate(f'Final: ${final_profit:.0f}M', 
             xy=(sim_results['month'].iloc[-1], final_profit),
             xytext=(sim_results['month'].iloc[-1]-15, final_profit+50),
             arrowprops=dict(arrowstyle='->', color='darkgreen', lw=2),
             fontsize=12, fontweight='bold', color='darkgreen')

plt.xlabel('Month', fontsize=12, fontweight='bold')
plt.ylabel('Cumulative Profit ($M)', fontsize=12, fontweight='bold')
plt.title('Cumulative Profit Trajectory Over 10-Year Horizon', fontsize=14, fontweight='bold')
plt.grid(True, alpha=0.3, linestyle=':')
plt.legend(loc='upper left', fontsize=10, framealpha=0.9)
plt.tight_layout()
plt.show()
```


**Chart 1: 累积利润轨迹图**

- 绿色填充区域显示10年累积利润的增长轨迹
- 深绿柱状图为每月利润，透明度设置便于观察趋势
- 红色星形标记为签约巨星的决策时间点
- 灰色虚线为年度分隔线，便于识别长期趋势

```python


# ========== Chart 2: Team Performance & Market Satisfaction (Dual Axis) ==========
fig, ax1 = plt.subplots(figsize=(14, 6))

# Wins on left axis
color_wins = 'tab:blue'
ax1.set_xlabel('Month', fontsize=12, fontweight='bold')
ax1.set_ylabel('Predicted Wins (per 82-game season)', fontsize=12, fontweight='bold', color=color_wins)
line1 = ax1.plot(sim_results['month'], sim_results['wins'], 
                 color=color_wins, linewidth=2.5, label='Predicted Wins', marker='o', markersize=3)
ax1.tick_params(axis='y', labelcolor=color_wins)

# Add win benchmarks
ax1.axhline(y=50, color='blue', linestyle=':', alpha=0.5, linewidth=1.5, label='Playoff Threshold (~50 wins)')
ax1.axhline(y=60, color='darkblue', linestyle=':', alpha=0.5, linewidth=1.5, label='Championship Contender (~60 wins)')

# Satisfaction on right axis
ax2 = ax1.twinx()
color_sat = 'tab:red'
ax2.set_ylabel('Market Satisfaction', fontsize=12, fontweight='bold', color=color_sat)
line2 = ax2.plot(sim_results['month'], sim_results['s_sat'], 
                 color=color_sat, linewidth=2.5, linestyle='--', label='Market Satisfaction', marker='s', markersize=3)
ax2.tick_params(axis='y', labelcolor=color_sat)

# Add satisfaction constraint
line3 = ax2.axhline(y=S_SAT_MIN, color='red', linestyle='-', alpha=0.7, linewidth=2, 
                    label=f'Min Constraint (S_sat ≥ {S_SAT_MIN:.0%})')

# Highlight violations (if any)
violations = sim_results[sim_results['s_sat'] < S_SAT_MIN]
if len(violations) > 0:
    ax2.scatter(violations['month'], violations['s_sat'], 
                color='darkred', s=100, marker='x', linewidths=3, zorder=5, label='Constraint Violation')

# Add year separators
for year in range(1, int(sim_results['month'].max()//12) + 1):
    ax1.axvline(x=year*12, color='gray', linestyle='--', alpha=0.2)

# Combine legends
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=10, framealpha=0.9)

plt.title('Team Performance vs Market Satisfaction Trade-off', fontsize=14, fontweight='bold')
ax1.grid(True, alpha=0.3, linestyle=':')
plt.tight_layout()
plt.show()
```


**Chart 2: 竞技表现与市场满意度双轴图**

- 左轴(蓝色)为预测胜场数，参考82场常规赛
- 右轴(红色)为市场满意度，范围0-1
- 水平参考线：50胜（季后赛门槛）、60胜（冠军竞争者）
- 红色实线为满意度最低约束，低于此线将触发约束惩罚


```python
# ========== Chart 3: Revenue Breakdown & Cost Structure ==========
plt.figure(figsize=(14, 6))

# Stacked area chart for revenue components (estimated breakdown)
# Ticket revenue ~ 35% of total, Sponsor ~ 23%, Broadcast ~ 32%, Merch ~ 10%
ticket_rev = sim_results['revenue'] * 0.35
sponsor_rev = sim_results['revenue'] * 0.23
broadcast_rev = sim_results['revenue'] * 0.32
merch_rev = sim_results['revenue'] * 0.10

plt.fill_between(sim_results['month'], 0, ticket_rev/1e6, 
                 alpha=0.7, color='steelblue', label='Ticket Revenue (~35%)')
plt.fill_between(sim_results['month'], ticket_rev/1e6, (ticket_rev+sponsor_rev)/1e6, 
                 alpha=0.7, color='lightblue', label='Sponsorship Revenue (~23%)')
plt.fill_between(sim_results['month'], (ticket_rev+sponsor_rev)/1e6, 
                 (ticket_rev+sponsor_rev+broadcast_rev)/1e6, 
                 alpha=0.7, color='cornflowerblue', label='Broadcast Revenue (~32%)')
plt.fill_between(sim_results['month'], (ticket_rev+sponsor_rev+broadcast_rev)/1e6, 
                 sim_results['revenue']/1e6, 
                 alpha=0.7, color='skyblue', label='Merchandise Revenue (~10%)')

# Total cost line
plt.plot(sim_results['month'], sim_results['cost']/1e6, 
         'r-', linewidth=2.5, label='Total Cost', marker='o', markersize=3)

# Net profit line
plt.plot(sim_results['month'], sim_results['profit']/1e6, 
         'g-', linewidth=3, label='Net Profit', marker='D', markersize=4)

# Add breakeven reference
plt.axhline(y=0, color='black', linestyle='-', alpha=0.5, linewidth=1)

# Annotate average monthly profit
avg_profit = sim_results['profit'].mean()/1e6
plt.axhline(y=avg_profit, color='green', linestyle=':', alpha=0.6, linewidth=2, 
            label=f'Avg Monthly Profit: ${avg_profit:.1f}M')

# Add year separators
for year in range(1, int(sim_results['month'].max()//12) + 1):
    plt.axvline(x=year*12, color='gray', linestyle='--', alpha=0.2)

plt.xlabel('Month', fontsize=12, fontweight='bold')
plt.ylabel('Amount ($M)', fontsize=12, fontweight='bold')
plt.title('Revenue Breakdown & Cost Structure Analysis', fontsize=14, fontweight='bold')
plt.legend(loc='upper left', fontsize=10, framealpha=0.9, ncol=2)
plt.grid(True, alpha=0.3, linestyle=':')
plt.tight_layout()
plt.show()
```



**Chart 3: 收入拆解与成本结构分析**

- 堆叠填充显示四类收入：门票(35%)、赞助(23%)、转播(32%)、周边(10%)
- 红线为总成本，绿线为净利润
- 绿色虚线为平均月利润，用作业绩基准


```python
# ========== Chart 4: Risk Factors & Decision Types ==========
plt.figure(figsize=(14, 6))

# Injury factor as area chart
plt.fill_between(sim_results['month'], 0.85, sim_results['injury_factor'], 
                 alpha=0.4, color='lightcoral', label='Injury Impact Zone')
plt.plot(sim_results['month'], sim_results['injury_factor'], 
         'coral', linewidth=2, label='Injury Factor', marker='o', markersize=4)

# Add injury severity zones
plt.axhline(y=1.0, color='green', linestyle='-', alpha=0.6, linewidth=1.5, label='No Injury (100%)')
plt.axhline(y=0.95, color='yellow', linestyle='--', alpha=0.5, linewidth=1.5, label='Minor Impact (95%)')
plt.axhline(y=0.90, color='orange', linestyle='--', alpha=0.5, linewidth=1.5, label='Moderate Impact (90%)')
plt.axhline(y=0.85, color='red', linestyle='--', alpha=0.5, linewidth=1.5, label='Severe Impact (85% - Floor)')

# Overlay decision types with color-coded markers
routine = sim_results[sim_results['action'] == 'routine']
trades = sim_results[sim_results['action'] == 'trade']
stars = sim_results[sim_results['action'] == 'sign_star']

plt.scatter(routine['month'], routine['injury_factor'], 
            color='green', s=80, marker='o', alpha=0.6, label='Routine Decision', edgecolors='darkgreen')
if len(trades) > 0:
    plt.scatter(trades['month'], trades['injury_factor'], 
                color='orange', s=120, marker='^', alpha=0.8, label='Trade Decision', edgecolors='darkorange', linewidths=2)
if len(stars) > 0:
    plt.scatter(stars['month'], stars['injury_factor'], 
                color='red', s=200, marker='*', alpha=0.9, label='Star Signing', edgecolors='darkred', linewidths=2)

# Add year separators
for year in range(1, int(sim_results['month'].max()//12) + 1):
    plt.axvline(x=year*12, color='gray', linestyle='--', alpha=0.2)

# Annotate decision count
plt.text(0.02, 0.98, f'Total Decisions:\nRoutine: {len(routine)}\nTrades: {len(trades)}\nStar Signings: {len(stars)}', 
         transform=plt.gca().transAxes, fontsize=10, verticalalignment='top',
         bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

plt.xlabel('Month', fontsize=12, fontweight='bold')
plt.ylabel('Injury Factor (Team Health Multiplier)', fontsize=12, fontweight='bold')
plt.title('Injury Risk & Strategic Decision Timeline', fontsize=14, fontweight='bold')
plt.ylim(0.82, 1.03)
plt.legend(loc='lower right', fontsize=9, framealpha=0.9, ncol=2)
plt.grid(True, alpha=0.3, linestyle=':')
plt.tight_layout()
plt.show()
```



**Chart 4: 风险因子与决策类型分布**

- 珊瑚色填充区域为伤病影响范围，值越低影响越大
- 不同颜色标记表示决策类型：绿色(常规)、橙色(交易)、红色(签约巨星)
- 水平参考线显示不同的伤病严重程度阈值




```python
# ========== Chart 5: Lagrangian Multipliers Evolution ==========
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

# Lambda CVaR
ax1.plot(sim_results['month'], sim_results['lambda_cvar'], 
         'purple', linewidth=2.5, label='λ_CVaR (Risk Penalty)', marker='o', markersize=4)
ax1.fill_between(sim_results['month'], 0, sim_results['lambda_cvar'], 
                 alpha=0.3, color='purple')
ax1.axhline(y=0, color='black', linestyle='-', alpha=0.5, linewidth=1)

# Highlight high penalty periods
high_cvar = sim_results[sim_results['lambda_cvar'] > sim_results['lambda_cvar'].quantile(0.75)]
if len(high_cvar) > 0:
    ax1.scatter(high_cvar['month'], high_cvar['lambda_cvar'], 
                color='darkred', s=100, marker='D', zorder=5, label='High Risk Periods', edgecolors='red', linewidths=2)

ax1.set_ylabel('λ_CVaR (Risk Constraint Multiplier)', fontsize=12, fontweight='bold')
ax1.set_title('Lagrangian Multipliers: Shadow Prices of Constraints', fontsize=14, fontweight='bold')
ax1.legend(loc='upper left', fontsize=10, framealpha=0.9)
ax1.grid(True, alpha=0.3, linestyle=':')

# Lambda Cap
ax2.plot(sim_results['month'], sim_results['lambda_cap'], 
         'darkorange', linewidth=2.5, label='λ_Cap (Salary Cap Penalty)', marker='s', markersize=4)
ax2.fill_between(sim_results['month'], 0, sim_results['lambda_cap'], 
                 alpha=0.3, color='orange')
ax2.axhline(y=0, color='black', linestyle='-', alpha=0.5, linewidth=1)

# Highlight high penalty periods
high_cap = sim_results[sim_results['lambda_cap'] > sim_results['lambda_cap'].quantile(0.75)]
if len(high_cap) > 0:
    ax2.scatter(high_cap['month'], high_cap['lambda_cap'], 
                color='darkred', s=100, marker='D', zorder=5, label='Cap Pressure Periods', edgecolors='red', linewidths=2)

# Add year separators for both subplots
for year in range(1, int(sim_results['month'].max()//12) + 1):
    ax1.axvline(x=year*12, color='gray', linestyle='--', alpha=0.2)
    ax2.axvline(x=year*12, color='gray', linestyle='--', alpha=0.2)

ax2.set_xlabel('Month', fontsize=12, fontweight='bold')
ax2.set_ylabel('λ_Cap (Salary Cap Multiplier)', fontsize=12, fontweight='bold')
ax2.legend(loc='upper left', fontsize=10, framealpha=0.9)
ax2.grid(True, alpha=0.3, linestyle=':')

# Add interpretation text
fig.text(0.5, 0.02, 'Higher multipliers indicate tighter constraints - shadow prices show marginal value of relaxing constraints', 
         ha='center', fontsize=10, style='italic', color='gray')

plt.tight_layout()
plt.subplots_adjust(bottom=0.06)
plt.show()
```



**Chart 5: 拉格朗日乘数演化**

- 上图：λ_CVaR表示风险约束的影子价格
- 下图：λ_Cap表示工资帽约束的影子价格
- 乘数越高表示约束越紧张，需要更谨慎的决策
- 红色菱形标记高压力期，需要重点关注


```python
# ========== Chart 6: Ticket Price Strategy & Impact ==========
fig, ax1 = plt.subplots(figsize=(14, 6))

# Ticket price adjustment as bars
color_ticket = 'tab:cyan'
ax1.bar(sim_results['month'], sim_results['ticket_price_adj']*100, 
        alpha=0.7, color=color_ticket, label='Ticket Price Adjustment (%)', edgecolor='darkblue', linewidth=0.5)
ax1.set_xlabel('Month', fontsize=12, fontweight='bold')
ax1.set_ylabel('Ticket Price Adjustment (%)', fontsize=12, fontweight='bold', color=color_ticket)
ax1.tick_params(axis='y', labelcolor=color_ticket)
ax1.axhline(y=0, color='black', linestyle='-', alpha=0.5, linewidth=1)

# Add price policy zones
ax1.axhline(y=5, color='green', linestyle=':', alpha=0.5, label='Moderate Increase (+5%)')
ax1.axhline(y=-5, color='orange', linestyle=':', alpha=0.5, label='Moderate Decrease (-5%)')

# Revenue on right axis
ax2 = ax1.twinx()
color_rev = 'tab:green'
ax2.set_ylabel('Total Revenue ($M)', fontsize=12, fontweight='bold', color=color_rev)
ax2.plot(sim_results['month'], sim_results['revenue']/1e6, 
         color=color_rev, linewidth=2.5, label='Total Revenue', marker='o', markersize=3)
ax2.tick_params(axis='y', labelcolor=color_rev)

# Add satisfaction overlay (as scatter with size)
ax2.scatter(sim_results['month'], sim_results['revenue']/1e6, 
            s=sim_results['s_sat']*200, alpha=0.3, color='gold', 
            label='Bubble Size = Satisfaction', edgecolors='orange', linewidths=0.5)

# Add year separators
for year in range(1, int(sim_results['month'].max()//12) + 1):
    ax1.axvline(x=year*12, color='gray', linestyle='--', alpha=0.2)

# Combine legends
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=10, framealpha=0.9)

plt.title('Dynamic Pricing Strategy: Ticket Adjustment vs Revenue Impact', fontsize=14, fontweight='bold')
ax1.grid(True, alpha=0.3, linestyle=':')
plt.tight_layout()
plt.show()
```





**Chart 6: 票价策略与市场响应**

- 气泡图显示票价调整对收入和满意度的双重影响
- 气泡大小代表收入影响程度，位置反映满意度变化
- 频繁的价格调整可能带来短期收益但损害长期品牌
