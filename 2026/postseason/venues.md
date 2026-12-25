# Shop the price: Kalshi vs Polymarket US

Pulled 2026-12-25 04:57 UTC. Each row is one team to win: the books' de-vigged consensus (fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges 0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and 0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin distribution where no book posts a moneyline.

Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five minutes before kickoff sat within 2 points of the books 84% of the time, and where the two differed by 2-5 points the books' side won about as often as the books said. The edge is small and the fee decides whether it survives, so the cheaper venue is worth checking every time.

| kickoff         | game                            | bet                       | fair   | fair_from   | kalshi   | polymarket   | polymarket_api   | best       | best_ev   | api_ev   |
|:----------------|:--------------------------------|:--------------------------|:-------|:------------|:---------|:-------------|:-----------------|:-----------|:----------|:---------|
| Dec 26 12:00 PM | Virginia vs Northwestern        | Virginia to win           | 47.1¢  | moneyline   | 47.7¢    | 48.7¢        | 46.5¢            | kalshi     | -1.4%     | +1.2%    |
| Dec 26 12:00 PM | Virginia vs Northwestern        | Northwestern to win       | 52.9¢  | moneyline   | 56.7¢    | 57.2¢        | 55.0¢            | kalshi     | -6.7%     | -3.8%    |
| Dec 26 02:00 PM | James Madison vs Pittsburgh     | Pittsburgh to win         | 33.6¢  | moneyline   | 34.5¢    | 34.9¢        | 33.0¢            | kalshi     | -2.8%     | +1.9%    |
| Dec 26 02:00 PM | James Madison vs Pittsburgh     | James Madison to win      | 66.4¢  | moneyline   | 69.5¢    | 70.4¢        | 68.5¢            | kalshi     | -4.5%     | -3.0%    |
| Dec 26 03:30 PM | Illinois vs North Carolina      | Illinois to win           | 30.1¢  | moneyline   | 30.4¢    | 30.7¢        | 28.9¢            | kalshi     | -1.1%     | +4.1%    |
| Dec 26 03:30 PM | Illinois vs North Carolina      | North Carolina to win     | 69.9¢  | moneyline   | 73.4¢    | 74.2¢        | 72.4¢            | kalshi     | -4.8%     | -3.5%    |
| Dec 26 05:30 PM | Marshall vs Central Michigan    | Central Michigan to win   | 42.0¢  | moneyline   | 40.7¢    | 41.1¢        | 39.0¢            | kalshi     | +3.3%     | +7.8%    |
| Dec 26 05:30 PM | Marshall vs Central Michigan    | Marshall to win           | 58.0¢  | moneyline   | 63.6¢    | 64.6¢        | 62.5¢            | kalshi     | -8.9%     | -7.2%    |
| Dec 26 07:30 PM | Minnesota vs UCF                | UCF to win                | 61.0¢  | moneyline   | 62.7¢    | 63.1¢        | 61.0¢            | kalshi     | -2.7%     | +0.0%    |
| Dec 26 07:30 PM | Minnesota vs UCF                | Minnesota to win          | 39.0¢  | moneyline   | 41.7¢    | 42.6¢        | 40.5¢            | kalshi     | -6.4%     | -3.7%    |
| Dec 28 02:00 PM | Army vs Virginia Tech           | Virginia Tech to win      | 56.7¢  | moneyline   | 54.7¢    | 55.7¢        | 53.5¢            | kalshi     | +3.5%     | +5.9%    |
| Dec 28 02:00 PM | Army vs Virginia Tech           | Army to win               | 43.3¢  | moneyline   | 49.8¢    | 50.2¢        | 48.0¢            | kalshi     | -12.9%    | -9.7%    |
| Dec 28 05:00 PM | Duke vs Arizona                 | Duke to win               | 33.2¢  | moneyline   | 34.5¢    | 34.4¢        | 32.5¢            | polymarket | -3.3%     | +2.5%    |
| Dec 28 05:00 PM | Duke vs Arizona                 | Arizona to win            | 66.8¢  | moneyline   | 69.5¢    | 70.9¢        | 69.0¢            | kalshi     | -4.0%     | -3.2%    |
| Dec 29 02:00 PM | East Carolina vs South Carolina | East Carolina to win      | 16.9¢  | moneyline   | 16.9¢    | 17.5¢        | 16.3¢            | kalshi     | -0.1%     | +3.9%    |
| Dec 29 02:00 PM | East Carolina vs South Carolina | South Carolina to win     | 83.1¢  | moneyline   | 85.9¢    | 86.4¢        | 85.3¢            | kalshi     | -3.3%     | -2.6%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson       | Oklahoma State to win     | 47.1¢  | moneyline   | 46.7¢    | 48.2¢        | 46.0¢            | kalshi     | +0.8%     | +2.3%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson       | Clemson to win            | 52.9¢  | moneyline   | 56.7¢    | 58.2¢        | 56.0¢            | kalshi     | -6.7%     | -5.5%    |
| Dec 29 09:00 PM | Houston vs Oregon               | Oregon to win             | 62.0¢  | moneyline   | 61.7¢    | 63.1¢        | 61.0¢            | kalshi     | +0.5%     | +1.7%    |
| Dec 29 09:00 PM | Houston vs Oregon               | Houston to win            | 38.0¢  | moneyline   | 42.7¢    | 42.6¢        | 40.5¢            | polymarket | -10.9%    | -6.2%    |
| Dec 30 11:30 AM | Louisville vs Auburn            | Louisville to win         | 29.1¢  | moneyline   | 28.4¢    | 28.6¢        | 26.9¢            | kalshi     | +2.7%     | +8.3%    |
| Dec 30 11:30 AM | Louisville vs Auburn            | Auburn to win             | 70.9¢  | moneyline   | 75.3¢    | 76.1¢        | 74.4¢            | kalshi     | -6.0%     | -4.8%    |
| Dec 30 03:00 PM | Penn State vs Kentucky          | Penn State to win         | 40.2¢  | moneyline   | 41.7¢    | 42.1¢        | 40.0¢            | kalshi     | -3.7%     | +0.4%    |
| Dec 30 03:00 PM | Penn State vs Kentucky          | Kentucky to win           | 59.9¢  | moneyline   | 62.7¢    | 63.6¢        | 61.5¢            | kalshi     | -4.5%     | -2.7%    |
| Dec 30 07:30 PM | Miami vs Utah                   | Utah to win               | 49.3¢  | model       | 49.8¢    |              |                  | kalshi     | -0.9%     |          |
| Dec 30 07:30 PM | Miami vs Utah                   | Miami to win              | 50.7¢  | model       | 54.7¢    |              |                  | kalshi     | -7.4%     |          |
| Dec 31 12:00 PM | Florida vs Nebraska             | Nebraska to win           | 43.5¢  | moneyline   | 43.7¢    | 44.7¢        | 42.5¢            | kalshi     | -0.5%     | +2.3%    |
| Dec 31 12:00 PM | Florida vs Nebraska             | Florida to win            | 56.5¢  | moneyline   | 59.7¢    | 61.2¢        | 59.0¢            | kalshi     | -5.4%     | -4.3%    |
| Dec 31 02:00 PM | SMU vs UCLA                     | UCLA to win               | 64.8¢  | moneyline   | 67.6¢    | 68.5¢        | 66.5¢            | kalshi     | -4.2%     | -2.6%    |
| Dec 31 02:00 PM | SMU vs UCLA                     | SMU to win                | 35.2¢  | moneyline   | 37.6¢    | 37.5¢        | 35.5¢            | polymarket | -6.0%     | -0.6%    |
| Dec 31 03:45 PM | USC vs Ole Miss                 | Ole Miss to win           | 48.9¢  | moneyline   | 48.7¢    | 50.2¢        | 48.0¢            | kalshi     | +0.2%     | +1.7%    |
| Dec 31 03:45 PM | USC vs Ole Miss                 | USC to win                | 51.1¢  | moneyline   | 54.7¢    | 56.2¢        | 54.0¢            | kalshi     | -6.6%     | -5.3%    |
| Dec 31 07:30 PM | Baylor vs Missouri              | Missouri to win           | 58.7¢  | moneyline   | 60.7¢    | 62.2¢        | 60.0¢            | kalshi     | -3.4%     | -2.2%    |
| Dec 31 07:30 PM | Baylor vs Missouri              | Baylor to win             | 41.3¢  | moneyline   | 43.7¢    | 44.7¢        | 42.5¢            | kalshi     | -5.4%     | -2.7%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame              | Notre Dame to win         | 77.1¢  | moneyline   | 77.3¢    | 78.0¢        | 76.4¢            | kalshi     | -0.3%     | +0.9%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame              | Iowa to win               | 22.9¢  | moneyline   | 26.3¢    | 26.5¢        | 24.9¢            | kalshi     | -12.9%    | -7.9%    |
| Jan 01 04:00 PM | BYU vs Georgia                  | Georgia to win            | 87.9¢  | moneyline   | 87.8¢    | 88.2¢        | 87.2¢            | kalshi     | +0.1%     | +0.7%    |
| Jan 01 04:00 PM | BYU vs Georgia                  | BYU to win                | 12.1¢  | moneyline   | 14.8¢    | 15.3¢        | 14.2¢            | kalshi     | -18.2%    | -14.8%   |
| Jan 01 08:00 PM | Texas vs Wake Forest            | Texas to win              | 60.4¢  | moneyline   | 62.7¢    | 63.6¢        | 61.5¢            | kalshi     | -3.7%     | -1.8%    |
| Jan 01 08:00 PM | Texas vs Wake Forest            | Wake Forest to win        | 39.6¢  | moneyline   | 41.7¢    | 42.1¢        | 40.0¢            | kalshi     | -4.9%     | -0.9%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin           | Wisconsin to win          | 41.3¢  | moneyline   | 42.7¢    | 43.7¢        | 41.5¢            | kalshi     | -3.1%     | -0.4%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin           | Oklahoma to win           | 58.7¢  | moneyline   | 61.7¢    | 62.2¢        | 60.0¢            | kalshi     | -4.9%     | -2.2%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech       | Louisiana Tech to win     | 25.7¢  | moneyline   | 25.3¢    | 27.6¢        | 25.9¢            | kalshi     | +1.5%     | -1.0%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech       | Memphis to win            | 74.4¢  | moneyline   | 78.2¢    | 78.0¢        | 76.4¢            | polymarket | -4.7%     | -2.7%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State      | North Dakota State to win | 77.9¢  | moneyline   | 79.2¢    | 80.8¢        | 79.3¢            | kalshi     | -1.6%     | -1.8%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State      | Ohio to win               | 22.1¢  | moneyline   | 24.2¢    | 24.4¢        | 22.9¢            | kalshi     | -9.0%     | -3.5%    |
| Jan 02 07:30 PM | Iowa State vs LSU               | LSU to win                | 70.3¢  | moneyline   | 72.4¢    | 74.7¢        | 72.9¢            | kalshi     | -3.0%     | -3.6%    |
| Jan 02 07:30 PM | Iowa State vs LSU               | Iowa State to win         | 29.7¢  | moneyline   | 31.5¢    | 32.3¢        | 30.4¢            | kalshi     | -5.5%     | -2.3%    |
