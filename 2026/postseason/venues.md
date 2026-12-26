# Shop the price: Kalshi vs Polymarket US

Pulled 2026-12-26 13:42 UTC. Each row is one team to win: the books' de-vigged consensus (fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges 0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and 0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin distribution where no book posts a moneyline.

Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five minutes before kickoff sat within 2 points of the books 84% of the time, and where the two differed by 2-5 points the books' side won about as often as the books said. The edge is small and the fee decides whether it survives, so the cheaper venue is worth checking every time.

| kickoff         | game                            | bet                       | fair   | fair_from   | kalshi   | polymarket   | polymarket_api   | best       | best_ev   | api_ev   |
|:----------------|:--------------------------------|:--------------------------|:-------|:------------|:---------|:-------------|:-----------------|:-----------|:----------|:---------|
| Dec 26 12:00 PM | Virginia vs Northwestern        | Virginia to win           | 46.0¢  | moneyline   | 44.7¢    | 45.7¢        | 43.5¢            | kalshi     | +2.8%     | +5.7%    |
| Dec 26 12:00 PM | Virginia vs Northwestern        | Northwestern to win       | 54.0¢  | moneyline   | 59.7¢    | 60.2¢        | 58.0¢            | kalshi     | -9.5%     | -6.9%    |
| Dec 26 02:00 PM | James Madison vs Pittsburgh     | Pittsburgh to win         | 28.6¢  | moneyline   | 29.4¢    | 30.2¢        | 28.4¢            | kalshi     | -2.7%     | +0.7%    |
| Dec 26 02:00 PM | James Madison vs Pittsburgh     | James Madison to win      | 71.4¢  | moneyline   | 74.4¢    | 74.7¢        | 72.9¢            | kalshi     | -4.0%     | -2.1%    |
| Dec 26 03:30 PM | Illinois vs North Carolina      | Illinois to win           | 28.6¢  | moneyline   | 29.4¢    | 29.7¢        | 27.9¢            | kalshi     | -2.7%     | +2.5%    |
| Dec 26 03:30 PM | Illinois vs North Carolina      | North Carolina to win     | 71.4¢  | moneyline   | 74.4¢    | 75.2¢        | 73.4¢            | kalshi     | -4.0%     | -2.8%    |
| Dec 26 05:30 PM | Marshall vs Central Michigan    | Central Michigan to win   | 37.9¢  | moneyline   | 38.6¢    | 39.1¢        | 37.0¢            | kalshi     | -2.0%     | +2.4%    |
| Dec 26 05:30 PM | Marshall vs Central Michigan    | Marshall to win           | 62.1¢  | moneyline   | 65.6¢    | 66.5¢        | 64.5¢            | kalshi     | -5.3%     | -3.6%    |
| Dec 26 07:30 PM | Minnesota vs UCF                | UCF to win                | 62.2¢  | moneyline   | 64.6¢    | 65.1¢        | 63.0¢            | kalshi     | -3.8%     | -1.3%    |
| Dec 26 07:30 PM | Minnesota vs UCF                | Minnesota to win          | 37.8¢  | moneyline   | 39.6¢    | 40.6¢        | 38.5¢            | kalshi     | -4.7%     | -1.8%    |
| Dec 28 02:00 PM | Army vs Virginia Tech           | Virginia Tech to win      | 56.7¢  | moneyline   | 54.7¢    | 55.2¢        | 53.0¢            | kalshi     | +3.5%     | +6.9%    |
| Dec 28 02:00 PM | Army vs Virginia Tech           | Army to win               | 43.3¢  | moneyline   | 49.8¢    | 50.7¢        | 48.5¢            | kalshi     | -12.9%    | -10.7%   |
| Dec 28 05:00 PM | Duke vs Arizona                 | Arizona to win            | 66.8¢  | moneyline   | 68.5¢    | 69.4¢        | 67.5¢            | kalshi     | -2.6%     | -1.1%    |
| Dec 28 05:00 PM | Duke vs Arizona                 | Duke to win               | 33.2¢  | moneyline   | 34.5¢    | 35.9¢        | 34.0¢            | kalshi     | -3.8%     | -2.1%    |
| Dec 29 02:00 PM | East Carolina vs South Carolina | East Carolina to win      | 16.9¢  | moneyline   | 16.9¢    | 16.9¢        | 15.8¢            | kalshi     | -0.1%     | +7.3%    |
| Dec 29 02:00 PM | East Carolina vs South Carolina | South Carolina to win     | 83.1¢  | moneyline   | 85.9¢    | 86.4¢        | 85.3¢            | kalshi     | -3.3%     | -2.6%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson       | Oklahoma State to win     | 47.1¢  | moneyline   | 46.7¢    | 47.7¢        | 45.5¢            | kalshi     | +0.8%     | +3.4%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson       | Clemson to win            | 52.9¢  | moneyline   | 56.7¢    | 58.2¢        | 56.0¢            | kalshi     | -6.7%     | -5.5%    |
| Dec 29 09:00 PM | Houston vs Oregon               | Oregon to win             | 62.0¢  | moneyline   | 61.7¢    | 62.6¢        | 60.5¢            | kalshi     | +0.5%     | +2.5%    |
| Dec 29 09:00 PM | Houston vs Oregon               | Houston to win            | 38.0¢  | moneyline   | 42.7¢    | 43.1¢        | 41.0¢            | kalshi     | -11.0%    | -7.3%    |
| Dec 30 11:30 AM | Louisville vs Auburn            | Louisville to win         | 29.1¢  | moneyline   | 28.4¢    | 28.6¢        | 26.9¢            | kalshi     | +2.7%     | +8.3%    |
| Dec 30 11:30 AM | Louisville vs Auburn            | Auburn to win             | 70.9¢  | moneyline   | 75.3¢    | 76.1¢        | 74.4¢            | kalshi     | -6.0%     | -4.8%    |
| Dec 30 03:00 PM | Penn State vs Kentucky          | Penn State to win         | 40.2¢  | moneyline   | 41.7¢    | 42.1¢        | 40.0¢            | kalshi     | -3.7%     | +0.4%    |
| Dec 30 03:00 PM | Penn State vs Kentucky          | Kentucky to win           | 59.9¢  | moneyline   | 62.7¢    | 64.6¢        | 62.5¢            | kalshi     | -4.5%     | -4.2%    |
| Dec 30 07:30 PM | Miami vs Utah                   | Utah to win               | 49.3¢  | model       | 50.7¢    |              |                  | kalshi     | -2.9%     |          |
| Dec 30 07:30 PM | Miami vs Utah                   | Miami to win              | 50.7¢  | model       | 52.8¢    |              |                  | kalshi     | -3.9%     |          |
| Dec 31 12:00 PM | Florida vs Nebraska             | Nebraska to win           | 43.5¢  | moneyline   | 43.7¢    | 44.7¢        | 42.5¢            | kalshi     | -0.5%     | +2.3%    |
| Dec 31 12:00 PM | Florida vs Nebraska             | Florida to win            | 56.5¢  | moneyline   | 59.7¢    | 61.7¢        | 59.5¢            | kalshi     | -5.4%     | -5.0%    |
| Dec 31 02:00 PM | SMU vs UCLA                     | SMU to win                | 35.2¢  | moneyline   | 35.6¢    | 37.5¢        | 35.5¢            | kalshi     | -0.9%     | -0.6%    |
| Dec 31 02:00 PM | SMU vs UCLA                     | UCLA to win               | 64.8¢  | moneyline   | 67.6¢    | 68.5¢        | 66.5¢            | kalshi     | -4.2%     | -2.6%    |
| Dec 31 03:45 PM | USC vs Ole Miss                 | Ole Miss to win           | 48.9¢  | moneyline   | 49.8¢    | 50.7¢        | 48.5¢            | kalshi     | -1.8%     | +0.7%    |
| Dec 31 03:45 PM | USC vs Ole Miss                 | USC to win                | 51.1¢  | moneyline   | 54.7¢    | 55.7¢        | 53.5¢            | kalshi     | -6.6%     | -4.4%    |
| Dec 31 07:30 PM | Baylor vs Missouri              | Baylor to win             | 41.3¢  | moneyline   | 42.7¢    | 44.7¢        | 42.5¢            | kalshi     | -3.1%     | -2.7%    |
| Dec 31 07:30 PM | Baylor vs Missouri              | Missouri to win           | 58.7¢  | moneyline   | 61.7¢    | 62.2¢        | 60.0¢            | kalshi     | -4.9%     | -2.2%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame              | Notre Dame to win         | 77.1¢  | moneyline   | 77.3¢    | 78.5¢        | 76.9¢            | kalshi     | -0.3%     | +0.3%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame              | Iowa to win               | 22.9¢  | moneyline   | 25.3¢    | 26.0¢        | 24.4¢            | kalshi     | -9.3%     | -6.0%    |
| Jan 01 04:00 PM | BYU vs Georgia                  | Georgia to win            | 87.9¢  | moneyline   | 87.8¢    | 88.7¢        | 87.7¢            | kalshi     | +0.1%     | +0.1%    |
| Jan 01 04:00 PM | BYU vs Georgia                  | BYU to win                | 12.1¢  | moneyline   | 14.8¢    | 14.8¢        | 13.7¢            | polymarket | -17.9%    | -11.6%   |
| Jan 01 08:00 PM | Texas vs Wake Forest            | Wake Forest to win        | 39.6¢  | moneyline   | 40.7¢    | 41.6¢        | 39.5¢            | kalshi     | -2.6%     | +0.3%    |
| Jan 01 08:00 PM | Texas vs Wake Forest            | Texas to win              | 60.4¢  | moneyline   | 62.7¢    | 64.1¢        | 62.0¢            | kalshi     | -3.7%     | -2.6%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin           | Wisconsin to win          | 41.3¢  | moneyline   | 42.7¢    | 44.2¢        | 42.0¢            | kalshi     | -3.1%     | -1.6%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin           | Oklahoma to win           | 58.7¢  | moneyline   | 61.7¢    | 62.2¢        | 60.0¢            | kalshi     | -4.9%     | -2.2%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech       | Louisiana Tech to win     | 25.7¢  | moneyline   | 26.3¢    | 27.1¢        | 25.4¢            | kalshi     | -2.5%     | +1.0%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech       | Memphis to win            | 74.4¢  | moneyline   | 78.2¢    | 79.4¢        | 77.9¢            | kalshi     | -5.0%     | -4.5%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State      | North Dakota State to win | 77.9¢  | moneyline   | 79.2¢    | 80.4¢        | 78.8¢            | kalshi     | -1.6%     | -1.2%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State      | Ohio to win               | 22.1¢  | moneyline   | 24.2¢    | 24.4¢        | 22.9¢            | kalshi     | -9.0%     | -3.5%    |
| Jan 02 07:30 PM | Iowa State vs LSU               | LSU to win                | 70.3¢  | moneyline   | 72.4¢    | 74.7¢        | 72.9¢            | kalshi     | -3.0%     | -3.6%    |
| Jan 02 07:30 PM | Iowa State vs LSU               | Iowa State to win         | 29.7¢  | moneyline   | 31.5¢    | 32.3¢        | 30.4¢            | kalshi     | -5.5%     | -2.3%    |
