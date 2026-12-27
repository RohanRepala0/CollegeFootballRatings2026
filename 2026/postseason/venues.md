# Shop the price: Kalshi vs Polymarket US

Pulled 2026-12-27 20:41 UTC. Each row is one team to win: the books' de-vigged consensus (fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges 0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and 0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin distribution where no book posts a moneyline.

Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five minutes before kickoff sat within 2 points of the books 84% of the time, and where the two differed by 2-5 points the books' side won about as often as the books said. The edge is small and the fee decides whether it survives, so the cheaper venue is worth checking every time.

| kickoff         | game                            | bet                       | fair   | fair_from   | kalshi   | polymarket   | polymarket_api   | best       | best_ev   | api_ev   |
|:----------------|:--------------------------------|:--------------------------|:-------|:------------|:---------|:-------------|:-----------------|:-----------|:----------|:---------|
| Dec 28 02:00 PM | Army vs Virginia Tech           | Virginia Tech to win      | 43.4¢  | moneyline   | 44.7¢    | 45.7¢        | 43.5¢            | kalshi     | -3.0%     | -0.3%    |
| Dec 28 02:00 PM | Army vs Virginia Tech           | Army to win               | 56.6¢  | moneyline   | 58.7¢    | 60.2¢        | 58.0¢            | kalshi     | -3.6%     | -2.4%    |
| Dec 28 05:00 PM | Duke vs Arizona                 | Arizona to win            | 75.1¢  | moneyline   | 77.3¢    | 77.5¢        | 75.9¢            | kalshi     | -2.8%     | -1.0%    |
| Dec 28 05:00 PM | Duke vs Arizona                 | Duke to win               | 24.9¢  | moneyline   | 26.3¢    | 27.1¢        | 25.4¢            | kalshi     | -5.4%     | -2.0%    |
| Dec 29 02:00 PM | East Carolina vs South Carolina | East Carolina to win      | 16.6¢  | moneyline   | 16.9¢    | 18.0¢        | 16.8¢            | kalshi     | -1.8%     | -0.9%    |
| Dec 29 02:00 PM | East Carolina vs South Carolina | South Carolina to win     | 83.4¢  | moneyline   | 84.9¢    | 85.5¢        | 84.3¢            | kalshi     | -1.9%     | -1.1%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson       | Oklahoma State to win     | 47.1¢  | moneyline   | 46.7¢    | 48.2¢        | 46.0¢            | kalshi     | +0.8%     | +2.3%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson       | Clemson to win            | 52.9¢  | moneyline   | 56.7¢    | 57.7¢        | 55.5¢            | kalshi     | -6.7%     | -4.7%    |
| Dec 29 09:00 PM | Houston vs Oregon               | Oregon to win             | 63.2¢  | moneyline   | 62.7¢    | 64.6¢        | 62.5¢            | kalshi     | +0.8%     | +1.1%    |
| Dec 29 09:00 PM | Houston vs Oregon               | Houston to win            | 36.8¢  | moneyline   | 40.7¢    | 41.1¢        | 39.0¢            | kalshi     | -9.5%     | -5.6%    |
| Dec 30 11:30 AM | Louisville vs Auburn            | Louisville to win         | 27.8¢  | moneyline   | 27.4¢    | 28.1¢        | 26.4¢            | kalshi     | +1.5%     | +5.1%    |
| Dec 30 11:30 AM | Louisville vs Auburn            | Auburn to win             | 72.2¢  | moneyline   | 76.3¢    | 76.6¢        | 74.9¢            | kalshi     | -5.3%     | -3.5%    |
| Dec 30 03:00 PM | Penn State vs Kentucky          | Penn State to win         | 40.2¢  | moneyline   | 39.6¢    | 40.1¢        | 38.0¢            | kalshi     | +1.3%     | +5.7%    |
| Dec 30 03:00 PM | Penn State vs Kentucky          | Kentucky to win           | 59.9¢  | moneyline   | 63.6¢    | 65.6¢        | 63.5¢            | kalshi     | -6.0%     | -5.7%    |
| Dec 30 07:30 PM | Miami vs Utah                   | Utah to win               | 48.9¢  | moneyline   | 50.7¢    | 51.2¢        | 49.0¢            | kalshi     | -3.7%     | -0.3%    |
| Dec 30 07:30 PM | Miami vs Utah                   | Miami to win              | 51.1¢  | moneyline   | 53.8¢    | 54.8¢        | 52.5¢            | kalshi     | -4.9%     | -2.6%    |
| Dec 31 12:00 PM | Florida vs Nebraska             | Nebraska to win           | 44.0¢  | moneyline   | 44.7¢    | 45.2¢        | 43.0¢            | kalshi     | -1.7%     | +2.2%    |
| Dec 31 12:00 PM | Florida vs Nebraska             | Florida to win            | 56.0¢  | moneyline   | 59.7¢    | 60.7¢        | 58.5¢            | kalshi     | -6.1%     | -4.2%    |
| Dec 31 02:00 PM | SMU vs UCLA                     | SMU to win                | 33.6¢  | moneyline   | 32.5¢    | 33.4¢        | 31.4¢            | kalshi     | +3.3%     | +6.7%    |
| Dec 31 02:00 PM | SMU vs UCLA                     | UCLA to win               | 66.4¢  | moneyline   | 71.5¢    | 72.3¢        | 70.4¢            | kalshi     | -7.1%     | -5.7%    |
| Dec 31 03:45 PM | USC vs Ole Miss                 | Ole Miss to win           | 48.4¢  | moneyline   | 48.7¢    | 49.7¢        | 47.5¢            | kalshi     | -0.7%     | +1.9%    |
| Dec 31 03:45 PM | USC vs Ole Miss                 | USC to win                | 51.6¢  | moneyline   | 54.7¢    | 56.2¢        | 54.0¢            | kalshi     | -5.8%     | -4.5%    |
| Dec 31 07:30 PM | Baylor vs Missouri              | Baylor to win             | 41.3¢  | moneyline   | 42.7¢    | 44.7¢        | 42.5¢            | kalshi     | -3.1%     | -2.7%    |
| Dec 31 07:30 PM | Baylor vs Missouri              | Missouri to win           | 58.7¢  | moneyline   | 61.7¢    | 62.2¢        | 60.0¢            | kalshi     | -4.9%     | -2.2%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame              | Notre Dame to win         | 77.7¢  | moneyline   | 77.3¢    | 78.5¢        | 76.9¢            | kalshi     | +0.5%     | +1.1%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame              | Iowa to win               | 22.3¢  | moneyline   | 25.3¢    | 26.0¢        | 24.4¢            | kalshi     | -11.8%    | -8.5%    |
| Jan 01 04:00 PM | BYU vs Georgia                  | Georgia to win            | 87.9¢  | moneyline   | 87.8¢    | 88.7¢        | 87.7¢            | kalshi     | +0.1%     | +0.1%    |
| Jan 01 04:00 PM | BYU vs Georgia                  | BYU to win                | 12.1¢  | moneyline   | 14.8¢    | 14.2¢        | 13.2¢            | polymarket | -14.7%    | -8.3%    |
| Jan 01 08:00 PM | Texas vs Wake Forest            | Texas to win              | 60.4¢  | moneyline   | 62.7¢    | 63.6¢        | 61.5¢            | kalshi     | -3.7%     | -1.8%    |
| Jan 01 08:00 PM | Texas vs Wake Forest            | Wake Forest to win        | 39.6¢  | moneyline   | 41.7¢    | 42.1¢        | 40.0¢            | kalshi     | -4.9%     | -0.9%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin           | Oklahoma to win           | 58.7¢  | moneyline   | 59.7¢    | 60.7¢        | 58.5¢            | kalshi     | -1.8%     | +0.2%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin           | Wisconsin to win          | 41.3¢  | moneyline   | 44.7¢    | 45.2¢        | 43.0¢            | kalshi     | -7.5%     | -3.9%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech       | Memphis to win            | 75.1¢  | moneyline   | 78.2¢    | 79.0¢        | 77.4¢            | kalshi     | -4.0%     | -2.9%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech       | Louisiana Tech to win     | 24.9¢  | moneyline   | 26.3¢    | 26.5¢        | 24.9¢            | kalshi     | -5.4%     | -0.0%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State      | North Dakota State to win | 77.9¢  | moneyline   | 79.2¢    | 79.9¢        | 78.4¢            | kalshi     | -1.6%     | -0.5%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State      | Ohio to win               | 22.1¢  | moneyline   | 24.2¢    | 25.5¢        | 23.9¢            | kalshi     | -9.0%     | -7.5%    |
| Jan 02 07:30 PM | Iowa State vs LSU               | LSU to win                | 70.3¢  | moneyline   | 72.4¢    | 73.3¢        | 71.4¢            | kalshi     | -3.0%     | -1.6%    |
| Jan 02 07:30 PM | Iowa State vs LSU               | Iowa State to win         | 29.7¢  | moneyline   | 31.5¢    | 32.3¢        | 30.4¢            | kalshi     | -5.5%     | -2.3%    |
