# NHI_analysis

野村ホールディングス（NHI）のfinancial statementsを、**companyがnode、moneyのflowがedge**のgraphとして、年次で整理したrepositoryです。

- period：2022年3月期〜2026年3月期（FY2026 = 2026年3月期）
- unit：graphとtableは **JPY bn（十億円）**、`data/statements.csv` は **JPY mn（百万円）**
- NHI連結はUS基準、NHI単体・NSC（野村證券）・NAM（野村アセットマネジメント）はJapan基準です。基準がdifferentなので、連結とのcompareはroughです。

## Graphの見方

各年に2枚あります。1枚目はmoneyのflow、2枚目はBSとPLのconnectionです。

### 1枚目：moneyのflow

boxがcompany、arrowがmoneyのflowです。

| edge | meaning | net incomeに入るか |
|---|---|---|
| blue | revenue | 入る |
| orange | cost | 入る |
| gray | group内部のfeeとinterest | 入る（連結ではremoveされる） |
| green | dividend、share buyback | receiveする側だけ入る。payする側では入らない |
| purpleのdashed | loan・借入金・社債の期末残高（stock） | 元本は入らない。interestだけが入る |

- boxの中は **in − out = net income** です。purpleと、payするgreenをexcludeしたarrowのsumとmatchします（scriptがrun時にcheckします）。
- dashed lineのinsideが連結です。連結のrevenueとcostは、titleの下にあります。連結はUS基準で、NIP・NSIなどとoutsideのflowをdrawしていないので、dashed lineをcrossするarrowのsumとはmatchしません。
- edgeのwidthは、amountがlargeなほどthickです。purpleだけはwidthがconstantです。
- graphのedgeは [`data/edges.csv`](data/edges.csv)、mergeするbeforeの細かい内訳は [`data/income_detail.csv`](data/income_detail.csv) にあります。

**Mergeしたarrowの内訳**

| arrow | 内訳 |
|---|---|
| NIP・NSI・NFPSなど → NHI「usage feeなど」 | system利用料（NSC以外）、商標使用料、rent、その他。商標使用料とrentにはNSC・NAMのpaymentもinclude |
| NHI →「人件費・IT・taxなど」 | 人件費、事務・IT、不動産、減価償却、特別損失、tax、その他 |
| NSC ←「tradingなど」 | trading、NHI以外とのinterest（net）、営業外・特別損益 |
| NSC →「その他のcost」 | 取引関係費、事務費（NHI以外）、不動産、その他 |
| NAM ←「dividendなど」 | NAMのsubsidiaryからのdividend、金銭の信託のP/L、営業外・特別損益 |
| NAM →「運用委託・sales fee」 | 調査費（運用の委託をinclude）、NSC以外へのsales fee |

FY2024のNSC → NHIのdividendの「※ +50.0」は、net incomeに入らない50.0が別にあるというmeaningです（下のassumptionを見てください）。

### 2枚目：どのasset・liabilityがflowを生んだか

各companyのBSを、左がassets、右がliabilitiesとnet assetsの箱でdrawしました。**PLのflowは、それを生んだitemに入るarrow、またはitemから出るarrow**です。

| arrow | meaning |
|---|---|
| blue（outsideから入る） | assetが生んだrevenue |
| orange（outsideへ出る） | liabilityが生んだcost。assetのlossも含む |
| purple | group内部のloanのinterest。borrowしたcompanyのliabilityから出て、lendしたcompany（NHI、またはNSC）のassetに入る |
| green | dividend、share buyback。payする側のnet assetsから出て、NHIの「関係会社の株式」に入る |
| gray | group内部のfee（sales fee、system利用料など） |

- **dashedの箱**は、BSのitemにひもづかないものです。client feeが入り、人件費やtaxが出ます。
- cellのcolorは、revenueを生んだものがblue、costやlossを生んだものがorange、flowを生まないものがgray、net assetsがgreenです。
- 各companyで、入るarrowのsum − 出るarrowのsum（payするdividendとbuybackをexclude）= **net income** です（scriptがrun時にcheckします）。assetのlossは「in」からsubtractしています。
- %は flow / 期末残高 です。arrowのwidthは、amountがlargeなほどthickです。
- cellのheightは、readできるようにminimumをsetしたので、amountに正確にはproportionalではありません。companyどうしのsizeもcompareできません。

**Company**

- **NFPS**（野村ファイナンシャル・プロダクツ・サービシズ）：Tokyoでderivativesやrepoなどのtradingをするcompanyです。NHIとNSCの両方からborrowしています。NHIからのloanの内訳がわかるFY2024以降だけ、単独の箱にしました。FY2022・FY2023は「NIP・NSI・NFPS など」にincludeしています。
- **NIP・NSI など**：ノムラ・インターナショナル PLC（London）、ノムラ・セキュリティーズ・インターナショナル（New York）と、そのほかの関係会社全部です。BSは省略し、NHIとのarrowだけをdrawしました。arrowのamountは、NHI全体のnumberからNSC・NAM・NFPSのぶんをsubtractしたものです。

**Itemとflowをmatchするときのassumption**

- **NSCの金融収益と金融費用**：itemごとの内訳がないので、「担保貸付金・現金など」（trading商品以外のassets全部）と「担保借入金など」（trading商品とNHIのloan以外のliabilities全部）にまとめました。実際には、trading商品のinterestも入ります。
- **NFPSの金融収益と金融費用**：NSCと同じ方法でまとめました。
- **NFPSの業務委託**：NIPとノムラ・アジアへのpaymentのsumです。FY2024は全額を確認できないので、「販管費」にまとめました。
- **NFPSのtax**：net incomeとの差なので、営業外損益もincludeします。refundなどでプラスの年は、入るarrowにしました。
- **NSCのtrading（NFPSも同じ）**：assetsとliabilitiesのtrading商品のnetなので、assetsのcellにまとめてwriteしました。
- **NHI単体の「その他」のasset**：systemやbuildingなどの固定資産をincludeするので、資産利用料とrentを生んだとassumeしました。
- **NHI単体の金融費用**：全部borrowing・bondから生まれたとassumeしました。
- **asset saleなど**：売ったassetは期末のBSに残らないので、ひもづけていません。
- 関係会社の株式は取得原価baseなので、subsidiaryのnet assetsのsumとはmatchしません。

## BSとPLをcombineしたratio

<!-- RATIO -->
| % | 2022/3 | 2023/3 | 2024/3 | 2025/3 | 2026/3 |
|---|---:|---:|---:|---:|---:|
| ROE NHI単体 | 7.0 | 6.8 | 3.5 | 5.2 | 5.3 |
| ROE NSC | 10.7 | 5.6 | 17.6 | 23.5 | 24.4 |
| ROE NAM | 28.6 | 29.9 | 38.1 | 58.5 | 61.6 |
| net assets / assets NHI単体 | 28.3 | 27.1 | 23.9 | 23.2 | 20.7 |
| net assets / assets NSC | 4.8 | 4.1 | 3.5 | 4.1 | 4.1 |
| net assets / assets NAM | 69.4 | 70.3 | 51.6 | 56.6 | 47.6 |
| NHI単体：receiveするinterest / loan残高 | 0.9 | 2.2 | 3.3 | 3.5 | 3.2 |
| NHI単体：payするinterest / borrowing・bond残高 | 0.8 | 2.3 | 3.5 | 3.8 | 3.3 |
| NAM：金銭の信託 / net assets | 41.5 | 48.0 | 74.4 | 66.8 | 90.1 |
<!-- /RATIO -->

ROE = net income / net assetsの期首・期末average です。

## Graph（年次）

### FY2026（2026年3月期）

![NHI group FY2026](figures/network_FY2026.png)

![BS and PL FY2026](figures/bs_FY2026.png)

### FY2025（2025年3月期）

![NHI group FY2025](figures/network_FY2025.png)

![BS and PL FY2025](figures/bs_FY2025.png)

### FY2024（2024年3月期）

![NHI group FY2024](figures/network_FY2024.png)

![BS and PL FY2024](figures/bs_FY2024.png)

### FY2023（2023年3月期）

![NHI group FY2023](figures/network_FY2023.png)

![BS and PL FY2023](figures/bs_FY2023.png)

### FY2022（2022年3月期）

![NHI group FY2022](figures/network_FY2022.png)

![BS and PL FY2022](figures/bs_FY2022.png)

## Statementsのtable

### NHI連結
<!-- CONS -->
| JPY bn | 2022/3 | 2023/3 | 2024/3 | 2025/3 | 2026/3 |
|---|---:|---:|---:|---:|---:|
| total revenue | 1,594.0 | 2,486.7 | 4,157.3 | 4,736.7 | 4,758.5 |
| net revenue | 1,363.9 | 1,335.6 | 1,562.0 | 1,892.5 | 2,167.7 |
| pretax profit | 226.6 | 149.5 | 273.9 | 472.0 | 539.8 |
| net income | 143.0 | 92.8 | 165.9 | 340.7 | 362.1 |
| total equity | 2,972.8 | 3,224.1 | 3,448.5 | 3,581.0 | 3,854.9 |
| total assets | 43,412.2 | 47,771.8 | 55,147.2 | 56,802.2 | 62,645.9 |
| operating cf | -862.8 | -694.8 | 132.6 | -678.6 | -843.0 |
| investing cf | -593.2 | -233.2 | -887.9 | -848.6 | -1,498.9 |
| financing cf | 1,112.7 | 1,283.9 | 1,012.9 | 1,679.7 | 2,095.9 |
| commissions | 332.3 | 279.9 | 364.1 | 407.0 | 455.3 |
| investment banking fees | 149.6 | 113.2 | 173.3 | 212.2 | 200.5 |
| asset management fees | 270.0 | 271.7 | 310.2 | 378.2 | 468.6 |
| trading | 368.8 | 563.3 | 491.6 | 580.1 | 696.9 |
| private equity debt | 30.8 | 14.5 | 11.9 | 7.6 | 12.6 |
| investment equity securities | 5.4 | -1.4 | 9.6 | 0.4 | 13.1 |
| other revenue | 152.8 | 130.9 | 175.8 | 223.3 | 241.8 |
| net interest | 54.1 | -36.5 | 25.6 | 83.6 | 78.9 |
| compensation | 529.5 | 605.8 | 673.5 | 732.4 | 829.5 |
| commissions paid | 105.2 | 119.2 | 137.3 | 177.5 | 221.9 |
| it communication | 184.3 | 209.5 | 217.1 | 227.0 | 248.4 |
| occupancy | 69.7 | 66.9 | 68.7 | 70.2 | 71.5 |
| business development | 15.6 | 22.6 | 24.2 | 27.1 | 33.7 |
| other expense | 232.9 | 162.0 | 167.2 | 186.4 | 222.9 |
| income tax | 80.1 | 57.8 | 96.6 | 124.7 | 165.4 |
| non controlling interest | 3.5 | -1.1 | 11.4 | 6.5 | 12.3 |
<!-- /CONS -->

### NHI単体
<!-- PARENT -->
| JPY bn | 2022/3 | 2023/3 | 2024/3 | 2025/3 | 2026/3 |
|---|---:|---:|---:|---:|---:|
| operating revenue | 355.5 | 472.3 | 557.3 | 665.6 | 704.5 |
| asset usage fee | 102.3 | 108.7 | 110.9 | 110.5 | 123.9 |
| rent income | 28.3 | 28.7 | 27.8 | 27.6 | 26.7 |
| trademark fee | 38.5 | 34.2 | 45.9 | 53.5 | 61.0 |
| dividend from affiliates | 127.5 | 150.7 | 108.6 | 175.4 | 199.6 |
| loan interest from affiliates | 52.7 | 134.7 | 239.7 | 274.8 | 270.8 |
| other revenue | 6.2 | 15.4 | 24.5 | 23.8 | 22.5 |
| operating expense | 247.8 | 358.8 | 480.4 | 538.6 | 544.9 |
| interest expense | 51.4 | 148.9 | 267.5 | 306.0 | 305.1 |
| ordinary profit | 114.6 | 122.0 | 83.7 | 140.7 | 161.4 |
| extraordinary gain | 109.7 | 82.1 | 20.2 | 1.7 | 3.6 |
| extraordinary loss | 13.4 | 8.3 | 5.0 | 5.0 | 25.4 |
| income tax | 34.5 | 21.5 | 8.3 | 4.7 | 6.5 |
| net income | 176.5 | 174.3 | 90.5 | 132.7 | 133.0 |
| shares of affiliates | 2,531.6 | 2,523.7 | 2,497.1 | 2,493.8 | 2,591.8 |
| net assets | 2,546.2 | 2,578.1 | 2,540.9 | 2,576.0 | 2,482.3 |
| total assets | 8,985.2 | 9,514.7 | 10,626.8 | 11,082.4 | 11,992.2 |
| dividend paid | 70.7 | 57.3 | 60.2 | 112.5 | 179.7 |
| share buyback | 39.6 | 24.7 | 61.0 | 59.0 | 101.5 |
| personnel | 48.3 | 53.7 | 54.6 | 66.9 | 71.1 |
| occupancy | 38.9 | 40.9 | 40.0 | 39.4 | 38.2 |
| office it | 66.7 | 74.5 | 77.1 | 85.2 | 87.3 |
| depreciation | 31.1 | 30.0 | 29.9 | 29.3 | 30.3 |
| taxes and dues | 4.2 | 2.6 | 3.5 | 3.0 | 3.4 |
| other expense | 7.2 | 8.2 | 7.8 | 8.8 | 9.4 |
| short term loans made | 3,624.5 | 3,428.3 | 4,954.9 | 5,073.6 | 5,243.3 |
| long term loans to affiliates | 2,085.0 | 2,679.0 | 2,214.2 | 2,714.6 | 3,317.8 |
| short term borrowings | 2,057.9 | 1,809.1 | 2,349.2 | 2,919.1 | 3,420.0 |
| bonds due within 1y | 30.0 | 100.0 | 287.0 | 550.2 | 549.0 |
| bonds | 2,113.4 | 2,705.5 | 2,972.0 | 2,685.0 | 3,112.3 |
| long term borrowings | 1,896.3 | 1,936.9 | 2,017.1 | 1,935.1 | 2,037.6 |
<!-- /PARENT -->

### NSC（単体）
<!-- NSC -->
| JPY bn | 2022/3 | 2023/3 | 2024/3 | 2025/3 | 2026/3 |
|---|---:|---:|---:|---:|---:|
| commissions received | 381.0 | 342.0 | 459.2 | 535.3 | 609.9 |
| trading | 128.1 | 153.3 | 179.1 | 201.8 | 205.2 |
| financial revenue | 71.0 | 91.9 | 132.1 | 145.3 | 166.2 |
| financial expense | 65.8 | 98.4 | 141.8 | 158.6 | 175.6 |
| net revenue | 514.3 | 488.8 | 628.6 | 723.8 | 805.7 |
| transaction related | 94.8 | 95.4 | 118.8 | 138.8 | 156.0 |
| personnel | 173.2 | 165.0 | 183.1 | 190.5 | 199.4 |
| occupancy | 33.9 | 32.9 | 31.4 | 31.2 | 30.3 |
| office it | 128.0 | 137.5 | 135.8 | 135.3 | 148.9 |
| depreciation | 1.4 | 1.4 | 1.0 | 1.2 | 1.1 |
| taxes and dues | 4.5 | 8.2 | 5.9 | 8.3 | 9.9 |
| other expense | 3.8 | 4.1 | 3.6 | 3.9 | 17.6 |
| operating profit | 74.7 | 44.3 | 148.9 | 214.6 | 242.5 |
| ordinary profit | 74.8 | 44.3 | 148.8 | 214.5 | 242.5 |
| pretax profit | 78.8 | 48.9 | 150.5 | 207.3 | 235.7 |
| income tax | 11.3 | 15.3 | 46.2 | 60.7 | 73.3 |
| net income | 67.5 | 33.6 | 104.3 | 146.5 | 162.4 |
| net assets | 618.9 | 585.3 | 603.1 | 646.4 | 687.3 |
| total assets | 12,831.0 | 14,373.2 | 17,078.9 | 15,605.7 | 16,784.4 |
| dividend paid | 85.0 | 67.5 | 83.6 | 104.3 | 121.5 |
| dividend paid from capital surplus | 0.0 | 0.0 | 50.0 | 0.0 | 0.0 |
| system fee paid to NHI | 91.4 | 97.7 | 98.0 | 98.4 | 109.7 |
| interest paid to NHI | 6.8 | 6.8 | 6.9 | 8.7 | 12.2 |
| short term borrowing from NHI | 104.0 | 15.9 | 133.0 | 52.7 | 70.6 |
| long term borrowing from NHI | 470.0 | 470.0 | 470.0 | 470.0 | 495.0 |
| asset trading | 3,407.1 | 2,897.4 | 3,850.9 | 4,622.8 | 6,738.0 |
| asset securities financing | 6,048.4 | 8,498.2 | 9,698.4 | 7,432.3 | 6,213.5 |
| asset cash | 1,113.1 | 1,336.7 | 1,187.7 | 1,931.1 | 1,399.3 |
| liability trading | 2,088.3 | 2,264.4 | 3,100.6 | 3,689.9 | 3,960.0 |
| liability securities financing | 6,143.1 | 7,284.8 | 8,714.1 | 6,501.1 | 6,718.1 |
<!-- /NSC -->

### NAM（単体）
<!-- NAM -->
| JPY bn | 2022/3 | 2023/3 | 2024/3 | 2025/3 | 2026/3 |
|---|---:|---:|---:|---:|---:|
| revenue | 133.9 | 132.0 | 146.2 | 179.8 | 206.7 |
| net income | 24.9 | 26.1 | 28.2 | 38.1 | 45.4 |
| net assets | 86.4 | 87.6 | 60.1 | 70.1 | 77.5 |
| total assets | 124.4 | 124.7 | 116.6 | 123.8 | 162.6 |
| dividend paid | 26.3 | 24.9 | 55.8 | 28.2 | 38.1 |
| fee paid to NSC | 29.1 | 27.2 | 30.3 | 40.3 | 48.2 |
| fund management fee | 115.7 | 113.5 | 124.7 | 155.8 | 178.3 |
| advisory fee | 17.7 | 18.2 | 21.2 | 23.7 | 28.0 |
| other revenue | 0.5 | 0.3 | 0.3 | 0.3 | 0.4 |
| commissions paid total | 39.1 | 38.7 | 43.3 | 56.9 | 67.1 |
| research expense | 26.6 | 29.1 | 33.1 | 38.1 | 40.9 |
| operating cost total | 71.0 | 73.6 | 82.5 | 101.8 | 115.7 |
| salaries | 12.0 | 11.3 | 13.1 | 14.1 | 16.5 |
| retirement benefit | 1.2 | 0.8 | 0.9 | 0.6 | 0.5 |
| sga total | 29.6 | 29.7 | 31.5 | 33.1 | 37.4 |
| operating profit | 33.4 | 28.8 | 32.2 | 44.8 | 53.5 |
| dividend received | 3.5 | 7.6 | 7.1 | 6.6 | 7.4 |
| money trust pl | -1.4 | -1.7 | -0.8 | -0.4 | -0.4 |
| interest paid to NHI | 0.0 | 0.0 | 0.1 | 0.2 | 0.5 |
| pretax profit | 35.5 | 35.4 | 38.7 | 53.1 | 60.2 |
| borrowing from NHI | 0.0 | 0.0 | 13.7 | 6.0 | 32.1 |
| asset money trust | 35.9 | 42.1 | 44.7 | 46.8 | 69.8 |
| asset securities | 29.3 | 21.9 | 0.0 | 0.0 | 0.0 |
| asset shares of affiliates | 9.2 | 10.0 | 9.5 | 6.6 | 6.9 |
<!-- /NAM -->

### NFPS（単体）
<!-- NFPS -->
| JPY bn | 2022/3 | 2023/3 | 2024/3 | 2025/3 | 2026/3 |
|---|---:|---:|---:|---:|---:|
| net revenue | n/a | 159.7 | 110.3 | 155.7 | 151.1 |
| trading | n/a | 252.0 | 115.2 | 123.7 | 154.4 |
| financial revenue | n/a | n/a | 261.4 | 281.8 | 220.0 |
| financial expense | n/a | 120.1 | 266.2 | 249.8 | 223.3 |
| sga total | n/a | 160.7 | 124.8 | 159.6 | 144.1 |
| outsourcing paid to affiliates | n/a | n/a | n/a | 105.2 | 87.8 |
| operating profit | n/a | -1.0 | -14.4 | -3.9 | 7.1 |
| net income | n/a | -5.6 | -7.7 | -2.6 | 5.6 |
| total assets | n/a | 11,591.9 | 9,003.3 | 10,915.9 | 10,832.9 |
| asset trading | n/a | n/a | 3,186.7 | 5,003.6 | 4,870.9 |
| liability trading | n/a | n/a | 2,905.6 | 3,014.7 | 3,087.5 |
| net assets | n/a | 299.7 | 292.0 | 289.4 | 295.0 |
| short term borrowing from NHI | n/a | n/a | 159.0 | 593.0 | 76.0 |
| long term borrowing from NHI | n/a | n/a | 349.3 | 345.8 | 361.8 |
| borrowing from NSC | n/a | n/a | 630.0 | 260.0 | 620.0 |
| interest paid to NHI | n/a | n/a | 19.4 | 22.5 | 21.9 |
| interest paid to NSC | n/a | n/a | 3.6 | 4.2 | 4.9 |
<!-- /NFPS -->

## Profitのボラティリティの分析

NHI連結・NSC・NAMのpre-tax profitが、毎年どれくらい動くかのcompareです。dataは `analysis/pretax_history.csv`（17/3〜26/3、JPY mn）です。

**method**：linear trendを引いた残りのボラティリティを、average profitで割ります。

$$p_t = a + b\,t + u_t, \qquad \text{volatility} = \frac{1}{\langle p \rangle}\sqrt{\frac{\sum_t u_t^2}{T-2}}$$

$p_t$ は $t$ 年目のpre-tax profit、$T$ は年の数です。

| | 17/3〜24/3 | 17/3〜26/3 |
|---|---:|---:|
| NHI連結 | 58.1% | 54.3% |
| NSC | 42.4% | 43.7% |
| NAM | 3.7% | 15.7% |

- **graphは17/3〜24/3です。** 直近2年（25/3・26/3）は、profit growthがlinear trendに乗らないため除いています。NAMは、直近2年を入れると15.7%に上がります。
- NHI連結の58.1%は、19/3のloss（−37.7 bn）の影響が大きいです。NHI連結にはNSCとNAMも入っています。
- 8年分のdataなので、estimateのerrorは大きいです。

### NSCとNAM

![NSCとNAM](analysis/nsc_vs_nam.png)

### NHI連結とNAM

![NHI連結とNAM](analysis/nhi_vs_nam.png)

### NAMの金銭の信託

NAMのpre-tax profitを、金銭の信託のP/Lとそれ以外に分けたものです。returnは、P/Lを期首と期末のaverage balanceで割っています。

![NAMの金銭の信託](analysis/nam_money_trust.png)

### NAMの半期net income

17/3〜26/3の20期（単体）です。下期は「通期 − 上期」で計算しています。dataとcalculationは [`analysis/nam_halfyear_net_income.xlsx`](analysis/nam_halfyear_net_income.xlsx) にあります。

$$p_t = a + b\,t + c\,d_t + u_t, \qquad \sigma^2 = \frac{\sum_t u_t^2}{T-3}$$

$p_t$ は半期 $t$ のnet income、$d_t$ は上期なら1、下期なら0です。直近2年（25/3・26/3）はoutlierとして除いています（$T = 16$）。

| | JPY bn | averageに対する% |
|---|---:|---:|
| 半期のボラティリティ $\sigma$ | 1.11 | 8.7% |
| 年率（$\sigma\sqrt{2}$） | 1.57 | 6.1% |

- 年率は、$u_t$ が半期ごとにindependentとassumeしたnumberです。通期のdata（17/3〜24/3）で計算すると4.4%です。
- 直近2年を入れると、年率は12.9%に上がります。
- 26/9（2026年9月期）の上期は、2026年12月27日の時点で未公表です。

![NAMの半期net income](analysis/nam_halfyear_net_income.png)

## Calculationしたnumberとassumption

discloseされたnumberではなく、subtractionなどでcalculateしたものです。

- **NHI単体 ← other affiliatesのdividend** = 関係会社受取配当金 − NSCのdividend − NAMのdividend
  - ※ FY2024のNSCのdividend 83.6のうち50.0は、資本剰余金からのdividendです。receiveする側では、通常、受取配当金ではなく株式の帳簿価額のdecreaseになるため、NHI単体のincomeには33.6だけを入れました。
- **NHI単体 ← other affiliatesのloan interest、system利用料** = 関係会社貸付金利息、資産利用料 − NSC・NAMのぶん。NSCの「情報処理システム利用料」が、NHI側の「資産利用料」にcountされるとassumeしています。
- **商標使用料、rent・その他**：相手のbreakdownがないので `affiliates` とwriteしました。関係会社以外からのsmallなamountもincludeします。
- **asset saleなど** = 特別利益 + 営業外損益（net）
- **NSCのその他の受入手数料** = 受入手数料 − NAMからのsales fee。NAMのstatementsのfeeが、全部NSCの受入手数料にcountされるとassumeしています。
- **NSCの事務費（NHI以外）** = 事務費 − NHIへのsystem利用料。system利用料が事務費にincludeされるとassumeしています。
- **NSCのinterest（net、NHI以外）** = 金融収益 − 金融費用 + NHIへのloan interest
- **NAMの営業外・特別損益**：dividend、金銭の信託、NHIへのinterestをsubtractしたremainです。
- **other affiliatesへのloan** = 短期貸付金 + 関係会社長期貸付金 − NSC・NAMへのloan。短期貸付金の相手が全部関係会社だとassumeしています。
- **bank・marketからの借入金**：NHI単体の負債の残高です。lenderに関係会社がincludeされる可能性があります。
- **NSCのdividend（FY2026）121.5**：2025年4月25日に決議された期末配当です。繰越利益剰余金のroll-forward `147,667 + 162,409 − 121,511 = 188,565`（JPY mn）が、期末残高とexactにmatchします。

## Sources

すべてcompanyまたは公的機関のpublic documentです（access：2026年12月26日〜27日）。IDは `data/statements.csv` と `analysis/pretax_history.csv` の `source` columnに対応します。

| ID | document | use |
|---|---|---|
| S1 | [野村ホールディングス 第122期 有価証券報告書（EDINET S100YC5C）](https://disclosure2dl.edinet-fsa.go.jp/searchdocument/pdf/S100YC5C.pdf) | NHI連結（5年分）、NHI単体（FY2025・FY2026、主要指標は5年分）、NSCのFY2026 |
| S2 | [野村ホールディングス 第119期 有価証券報告書](https://www.nomuraholdings.com/jp/investor/library/report/main/04/teaserItems5/0/linkList/0/link/119_full_jsec.pdf) | NHI単体（FY2022・FY2023） |
| S3 | [野村ホールディングス 第120期 有価証券報告書（EDINET S100TTEY、gBizINFO）](https://info.gbiz.go.jp/hojin/edinetDownload?docId=S100TTEY) | NHI単体（FY2024） |
| S4 | 野村證券 決算公告 [2022年3月期](https://www.nomura.co.jp/guide/pdf/20220701.pdf)・[2023年3月期](https://www.nomura.co.jp/guide/pdf/20230629.pdf) | NSC（FY2022・FY2023） |
| S5 | [野村證券 業務及び財産の状況に関する説明書 2025年3月期](https://www.nomuraholdings.com/jp/company/group/nsc/nsc/main/0111/teaserItems1/0/tableContents/014/multiFileUpload20/link/disclosure_2025.pdf) | NSC（FY2024・FY2025） |
| S6 | [野村證券 決算公告 2026年3月期](https://www.nomura.co.jp/guide/pdf/20260701.pdf) | NSC（FY2026） |
| S7 | 野村證券 業務及び財産の状況に関する説明書 [2022年3月期](https://www.nomuraholdings.com/jp/company/group/nsc/nsc/main/0111/teaserItems1/0/tableContents/01/multiFileUpload20/link/disclosure_2022.pdf)・[2023年3月期](https://www.nomuraholdings.com/jp/company/group/nsc/nsc/main/0111/teaserItems1/0/tableContents/00/multiFileUpload20/link/disclosure_2023.pdf) ※、S5 | NSCのdividend |
| S8 | [野村アセットマネジメント 財務状況等 2022年3月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_202203.pdf) | NAM（FY2022） |
| S9 | [野村アセットマネジメント 財務状況等 2024年3月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_202403.pdf) | NAM（FY2023・FY2024） |
| S10 | [野村アセットマネジメント 財務状況等 2026年3月期](https://nomura-am.co.jp/corporate/zaimu/pdf/c_202603.pdf) | NAM（FY2025・FY2026） |
| S11 | [野村ホールディングス 2026年3月期 決算短信](https://finance-frontend-pc-dist.west.edge.storage-yahoo.jp/disclosure/20260424/20260423509338.pdf) | NHI連結のcostの内訳（FY2025・FY2026） |
| S12 | 野村證券 決算公告 [2024年3月期](https://www.nomura.co.jp/guide/pdf/20240701.pdf)・[2025年3月期](https://www.nomura.co.jp/guide/pdf/20250701.pdf) | NSCのBSの内訳（FY2024・FY2025） |
| S13 | [野村證券 業務及び財産の状況に関する説明書 2021年3月期](https://www.nomuraholdings.com/jp/company/group/nsc/nsc/main/0111/teaserItems1/0/tableContents/02/multiFileUpload20/link/disclosure_2021.pdf) ※ | NSCのFY2022の期首net assets（NHIはS2、NAMはS8） |
| S14 | [NFPS 業務及び財産の状況に関する説明書 2026年3月期（日本証券業協会）](https://www.jsda.or.jp/kyoukaiin/kyoukaiin/files/1187_nomurafps_202603.pdf) | NFPS（FY2025・FY2026） |
| S15 | [NFPS 業務及び財産の状況に関する説明書 2025年3月期（日本証券業協会）](https://www.jsda.or.jp/kyoukaiin/kyoukaiin/files/1187_nomurafps_202503.pdf) | NFPS（FY2024） |
| S16 | [NFPS 第12期決算公告（gBizINFO）](https://info.gbiz.go.jp/hojin/financialstatement?kessanJohoId=cd00785e-6e0d-48d4-8815-de81d14fdbde) | NFPS（FY2023） |
| S17 | [野村ホールディングス 第114期 有価証券報告書（EDINET S100DACW）](https://disclosure2dl.edinet-fsa.go.jp/searchdocument/pdf/S100DACW.pdf)・[Form 6-K/A（SEC、2021年3月期までの5年分）](https://www.sec.gov/Archives/edgar/data/1163653/000119312524167441/d834980d6ka.htm) ※ | NHI連結のpre-tax profit（17/3〜21/3） |
| S18 | 野村證券 業務及び財産の状況に関する説明書 [2018年3月期](https://www.nomuraholdings.com/jp/company/group/nsc/nsc/main/0111/teaserItems1/0/tableContents/05/multiFileUpload20/link/disclosure_2018.pdf)・[2020年3月期](https://www.nomuraholdings.com/jp/company/group/nsc/nsc/main/0111/teaserItems1/0/tableContents/03/multiFileUpload20/link/disclosure_2020.pdf) ※ | NSCのpre-tax profit（17/3〜20/3。21/3はS13） |
| S19 | 野村アセットマネジメント 財務状況等 [2018年3月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_201803.pdf)・[2020年3月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_202003.pdf) | NAMのpre-tax profitと金銭の信託（17/3〜20/3。21/3・22/3はS8） |
| S20 | 野村アセットマネジメント 財務状況等（中間） [2016年9月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_h2809.pdf)・[2017年9月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_h2909.pdf)・[2018年9月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_201809.pdf)・[2019年9月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_201909.pdf)・[2020年9月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_202009.pdf)・[2021年9月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_202109.pdf)・[2022年9月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_202209.pdf)・[2023年9月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_202309.pdf)・[2024年9月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_202409.pdf)・[2025年9月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_202509.pdf) | NAMの上期net income（通期はS8・S9・S10・S19） |

※ S13と、S7のPDF（2022年3月期・2023年3月期）はopenできず、search resultに表示された抜粋からreadしました。S17・S18も、原本はopenせずに同じ方法でreadしました。ほかのnumberも、PDFのtextから自動でextractしたものです。importantなuseのbeforeに、原本とcompareしてください。

## Build

```bash
pip install matplotlib openpyxl
python scripts/build.py          # 年次のgraphとtable
python analysis/volatility.py    # profitのボラティリティ
python analysis/nam_halfyear_vol.py  # NAMの半期net income
```

`data/statements.csv` をeditしてrunすると、graph、`data/edges.csv`、このREADMEのtableがupdateされます。in − out がnet incomeとmatchすること、内訳のsumがtotalとmatchすること、NSC・NAMのnet assetsのroll-forwardは、run時に自動でcheckします。
