# Shop the price: Kalshi vs Polymarket US

Pulled 2026-12-28 13:42 UTC. Each row is one team to win: the books' de-vigged consensus (fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges 0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and 0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin distribution where no book posts a moneyline.

Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five minutes before kickoff sat within 2 points of the books 84% of the time, and where the two differed by 2-5 points the books' side won about as often as the books said. The edge is small and the fee decides whether it survives, so the cheaper venue is worth checking every time.

| kickoff         | game                            | bet                       | fair   | fair_from   | kalshi   | polymarket   | polymarket_api   | best       | best_ev   | api_ev   |
|:----------------|:--------------------------------|:--------------------------|:-------|:------------|:---------|:-------------|:-----------------|:-----------|:----------|:---------|
| Dec 28 02:00 PM | Army vs Virginia Tech           | Army to win               | 62.8¢  | moneyline   | 64.6¢    | 65.1¢        | 63.0¢            | kalshi     | -2.9%     | -0.3%    |
| Dec 28 02:00 PM | Army vs Virginia Tech           | Virginia Tech to win      | 37.2¢  | moneyline   | 39.6¢    | 40.6¢        | 38.5¢            | kalshi     | -6.1%     | -3.3%    |
| Dec 28 05:00 PM | Duke vs Arizona                 | Duke to win               | 24.1¢  | moneyline   | 24.2¢    | 24.9¢        | 23.4¢            | kalshi     | -0.4%     | +3.3%    |
| Dec 28 05:00 PM | Duke vs Arizona                 | Arizona to win            | 75.8¢  | moneyline   | 79.2¢    | 79.4¢        | 77.9¢            | kalshi     | -4.2%     | -2.6%    |
| Dec 29 02:00 PM | East Carolina vs South Carolina | South Carolina to win     | 82.8¢  | moneyline   | 84.0¢    | 85.0¢        | 83.8¢            | kalshi     | -1.4%     | -1.1%    |
| Dec 29 02:00 PM | East Carolina vs South Carolina | East Carolina to win      | 17.2¢  | moneyline   | 18.0¢    | 18.6¢        | 17.3¢            | kalshi     | -4.6%     | -0.7%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson       | Oklahoma State to win     | 47.1¢  | moneyline   | 46.7¢    | 47.2¢        | 45.0¢            | kalshi     | +0.8%     | +4.6%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson       | Clemson to win            | 52.9¢  | moneyline   | 57.7¢    | 58.7¢        | 56.5¢            | kalshi     | -8.3%     | -6.4%    |
| Dec 29 09:00 PM | Houston vs Oregon               | Oregon to win             | 63.2¢  | moneyline   | 64.6¢    | 65.6¢        | 63.5¢            | kalshi     | -2.2%     | -0.5%    |
| Dec 29 09:00 PM | Houston vs Oregon               | Houston to win            | 36.8¢  | moneyline   | 39.6¢    | 40.1¢        | 38.0¢            | kalshi     | -7.2%     | -3.1%    |
| Dec 30 11:30 AM | Louisville vs Auburn            | Louisville to win         | 26.8¢  | moneyline   | 27.4¢    | 27.1¢        | 25.4¢            | polymarket | -0.8%     | +5.7%    |
| Dec 30 11:30 AM | Louisville vs Auburn            | Auburn to win             | 73.2¢  | moneyline   | 76.3¢    | 78.0¢        | 76.4¢            | kalshi     | -4.1%     | -4.2%    |
| Dec 30 03:00 PM | Penn State vs Kentucky          | Penn State to win         | 38.9¢  | moneyline   | 37.6¢    | 38.5¢        | 36.5¢            | kalshi     | +3.5%     | +6.7%    |
| Dec 30 03:00 PM | Penn State vs Kentucky          | Kentucky to win           | 61.1¢  | moneyline   | 66.6¢    | 67.5¢        | 65.5¢            | kalshi     | -8.3%     | -6.7%    |
| Dec 30 07:30 PM | Miami vs Utah                   | Miami to win              | 51.1¢  | moneyline   | 52.8¢    | 53.8¢        | 51.5¢            | kalshi     | -3.1%     | -0.8%    |
| Dec 30 07:30 PM | Miami vs Utah                   | Utah to win               | 48.9¢  | moneyline   | 51.7¢    | 52.2¢        | 50.0¢            | kalshi     | -5.6%     | -2.3%    |
| Dec 31 12:00 PM | Florida vs Nebraska             | Florida to win            | 56.0¢  | moneyline   | 57.7¢    | 59.2¢        | 57.0¢            | kalshi     | -2.9%     | -1.7%    |
| Dec 31 12:00 PM | Florida vs Nebraska             | Nebraska to win           | 44.0¢  | moneyline   | 45.7¢    | 46.7¢        | 44.5¢            | kalshi     | -3.8%     | -1.2%    |
| Dec 31 02:00 PM | SMU vs UCLA                     | SMU to win                | 32.9¢  | moneyline   | 31.5¢    | 32.3¢        | 30.4¢            | kalshi     | +4.7%     | +8.2%    |
| Dec 31 02:00 PM | SMU vs UCLA                     | UCLA to win               | 67.1¢  | moneyline   | 72.4¢    | 72.8¢        | 70.9¢            | kalshi     | -7.4%     | -5.5%    |
| Dec 31 03:45 PM | USC vs Ole Miss                 | Ole Miss to win           | 48.4¢  | moneyline   | 48.7¢    | 50.2¢        | 48.0¢            | kalshi     | -0.7%     | +0.8%    |
| Dec 31 03:45 PM | USC vs Ole Miss                 | USC to win                | 51.6¢  | moneyline   | 54.7¢    | 55.7¢        | 53.5¢            | kalshi     | -5.8%     | -3.6%    |
| Dec 31 07:30 PM | Baylor vs Missouri              | Missouri to win           | 58.7¢  | moneyline   | 59.7¢    | 61.2¢        | 59.0¢            | kalshi     | -1.8%     | -0.6%    |
| Dec 31 07:30 PM | Baylor vs Missouri              | Baylor to win             | 41.3¢  | moneyline   | 43.7¢    | 44.7¢        | 42.5¢            | kalshi     | -5.4%     | -2.7%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame              | Notre Dame to win         | 77.7¢  | moneyline   | 78.2¢    | 79.0¢        | 77.4¢            | kalshi     | -0.7%     | +0.4%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame              | Iowa to win               | 22.3¢  | moneyline   | 25.3¢    | 25.5¢        | 23.9¢            | kalshi     | -11.8%    | -6.6%    |
| Jan 01 04:00 PM | BYU vs Georgia                  | Georgia to win            | 87.9¢  | moneyline   | 87.8¢    | 88.2¢        | 87.2¢            | kalshi     | +0.1%     | +0.7%    |
| Jan 01 04:00 PM | BYU vs Georgia                  | BYU to win                | 12.1¢  | moneyline   | 14.8¢    | 14.8¢        | 13.7¢            | polymarket | -17.9%    | -11.6%   |
| Jan 01 08:00 PM | Texas vs Wake Forest            | Texas to win              | 60.4¢  | moneyline   | 62.7¢    | 64.1¢        | 62.0¢            | kalshi     | -3.7%     | -2.6%    |
| Jan 01 08:00 PM | Texas vs Wake Forest            | Wake Forest to win        | 39.6¢  | moneyline   | 41.7¢    | 41.6¢        | 39.5¢            | polymarket | -4.8%     | +0.3%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin           | Oklahoma to win           | 57.5¢  | moneyline   | 59.7¢    | 61.2¢        | 59.0¢            | kalshi     | -3.7%     | -2.5%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin           | Wisconsin to win          | 42.5¢  | moneyline   | 44.7¢    | 45.7¢        | 43.5¢            | kalshi     | -5.0%     | -2.4%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech       | Louisiana Tech to win     | 24.9¢  | moneyline   | 25.3¢    | 26.5¢        | 24.9¢            | kalshi     | -1.6%     | -0.0%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech       | Memphis to win            | 75.1¢  | moneyline   | 78.2¢    | 78.5¢        | 76.9¢            | kalshi     | -4.0%     | -2.3%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State      | North Dakota State to win | 77.9¢  | moneyline   | 79.2¢    | 79.9¢        | 78.4¢            | kalshi     | -1.6%     | -0.5%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State      | Ohio to win               | 22.1¢  | moneyline   | 24.2¢    | 26.0¢        | 24.4¢            | kalshi     | -9.0%     | -9.5%    |
| Jan 02 07:30 PM | Iowa State vs LSU               | LSU to win                | 70.3¢  | moneyline   | 72.4¢    | 72.8¢        | 70.9¢            | kalshi     | -3.0%     | -0.9%    |
| Jan 02 07:30 PM | Iowa State vs LSU               | Iowa State to win         | 29.7¢  | moneyline   | 31.5¢    | 32.3¢        | 30.4¢            | kalshi     | -5.5%     | -2.3%    |
