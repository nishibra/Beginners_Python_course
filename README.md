## Beginners Python course
# 自律走行ロボット（倒立振子）プログラミング講座
### Raspberry Pi Pico × MicroPythonを使って 
### 〜 GY-BNO055姿勢センサとKRSモータを制御して、倒れないロボット作りに挑戦しよう！ 〜

## 第4回開催日	2027年1月9日（土）13:00スタート
### 使用機材(3回)  Raspberry Pi Pico + USBケーブル + pico拡張ボード+シリアル変換I/F+KRSサーボ付き台車+バッテリー、ご自宅のWindows11-PC（インターネット接続,Gemini,Mujoco,Thonnyインストール済み) 

[教材用の電子回路はこちらをご参照ください。](https://github.com/nishibra/ROBO-ONE_Beginners_auto/blob/main/Electronic_Circuit.md)

[倒立伸子の動画](https://www.youtube.com/shorts/Del15TIizIo)

---

## ■ 概要

| 項目 | 内容 |
| :--- | :--- |
| **受講料** | 無料（教材はご準備ください / オンライン開催） |
| **開催方法** | オンライン（Zoom） ※ご自宅から安心して受講いただけます |
| **開催日程** | 2026年10月〜2027年1月（3ヶ月間 / 月2回程度） |
| **講義時間** | 土曜日 2時間  |
| **対象レベル** | 小学生高学年 〜 高校生向け入門講座（プログラミング未経験・初心者歓迎！） |
---

## ■ カリキュラム構成（全5回 / 3ヶ月間）

### 【第1回終了】 【準備編】Pico超入門 と プログラミングのきほん（10月17日（土）10:00-12:00）
* Zoomでのオンライン受講方法と環境チェック、Thonny（ソニー）の使い方マスター
* MicroPythonの基本（数字・計算・「もし〜なら」・「くりかえし」）
* オンボードLEDをプログラミングでピカピカ光らせる「Lチカ」ミッション！

### 教材

![教材1](pics/pico.jpg)

-----

#### 第1回講座概要
まずGoogle Geminiをインストールします。次にThonnyをインストールし、起動後MicroPythonとpicoの起動ファイルをインストールします。
ポイントは以下のインストール画面の設定です。お持ちのpicoと同じvariantを設定してください。

[インストール画面](pics/inst_mcpython.png)

Lチカのプログラム以降は動画をご覧ください。なおPythonコードはリポジトリーに上げました。s1_07_Lchika.pyなど参照ください。

[講座動画](https://youtu.be/fTwlqjTaRik)

### 【第2回終了】 高性能IMUセンサ（GY-BNO055）でロボットの「へいこうかんかく」を測ろう！（11月14日（土）13:00-15:00）
* 本格9軸センサ GY-BNO055 の特徴とI2C通信での接続方法
* センサ内部のフュージョン機能を使って「正確な傾き角度（オイラー角）」を即座に取得
* Picoを傾けるとパソコン画面の角度表示が滑らかに反応するリアルタイム実験

### 教材 
(picoは第一回で使用したもの。何でもよい。imuと拡張ボードは接続してご準備してください。)

![教材2](pics/imu.jpg)

#### 第2回講座概要
I2C,IMUについて解説しました。
オイラー角の取得、クォータニオンの取得などPrompt例を参考にコードを作成しました。
最後に今後の活用を目的にMujocoをインストールし、IMUデータをもとにIMUを3D画像で表示しました。

[講座動画](https://youtu.be/6UJTTnRxG5U)


### 【第3回終了】 ロボットの足（KRSサーボモータ）を自由自在に動かそう！（12月12日（土）13:00-15:00 ）
* 普通のモータとサーボモータの違い（指定した角度でピッタリ止まる仕組み）
* シリアル通信（UART）を使って、Picoからモータへ「○度へ動け」と命令送信
* モータを首振りのように滑らかに往復運動させるプログラムを作成

### 教材 
(第二回の教材に加えてSerial変換I/F、分配器、バッテリー、サーボモータおよびバッテリー)

![電子回路](pics/s_servo_b.jpg)

#### 第3回講座概要
 シリアル通信（UART）: 非同期通信方式。送信・受信ラインを持ち、ボーレートを合わせることで通信を行う
- ICS 3.6プロトコル: 近藤科学製サーボモーター向けの半二重シリアル通信方式。1本の信号ラインで送受信を行い、デイジーチェーン接続が可能
- 回転モードと角度制御モード: サーボモーターの動作モード。足回りには回転モード、アームには角度制御モードを使用
- MujocoでPID制御: 比例（P）・積分（I）・微分（D）の3要素による制御方式。倒立振子制御に使用
などを解説しました。
今回動画はありません。(録画忘れの為)　代りにZoomのAI議事録をご覧ください。

[ZoomのAI議事録](s3_8_講座3議事録.md)

### 【第4回】 たったまま倒れない「コントロールの魔法（PID制御）」（1月9日（土）13:00-15:00）
* Mujocoで、比例(P)・積分(I)・微分(D)の感覚を直感体験
* 傾きにあわせてモータをどちらへどれくらい回すか計算するバランス計算プログラム作成
* GY-BNO055センサ読み取り → バランス計算 → モータ出力の一連ループを合体して実機テスト！
*  倒れそう（±15度超）になったら自動でモータを止める「転倒安全ブレーキ」の組込

### 教材 
(今までの教材すべて)

### 【第5回】 倒れないロボット完成！ふんばりコンテスト＆オンライン発表会（1月30日（土）13:00-15:00）
* パラメータ（P・I・Dの強さ）を調整して一番シャキッと立つベストな数値を捜索
* 強化学習を使ってみる
* アームとコントローラーを接続して操縦型ロボットの完成
* 自立型へのヒント

### 教材 
(アームとコントローラーを追加)

---

## ■ご準備について

* **【受講方法】** ZoomミーティングURLは事前にお送りします。氏名/年齢/保護者氏名/e-mailをお知らせください。
* **【ご家庭でご用意いただくもの】** インターネットに接続できるパソコン（Windows11）※Webカメラ・マイク
* **【教材】**
* ご要望があればセットを準備します。お問い合わせください。

---

[ROBO-ONE Beginners公認ロボット](https://kondo-robot.com/archives/22223)

<ご購入方法>

[KXR-R2K ローバー型K（自律タイプ）](https://store.shopping.yahoo.co.jp/robotyuenchi/ko-213.html)

[KXR-R2B ローバー型B（操縦タイプ）](https://store.shopping.yahoo.co.jp/robotyuenchi/ko-212.html)

### 今後使用するの教材(ご要望がありましたのでセットを準備しました。)
2回以降の講座から使用する教材を準備しました。CPU/バッテリー/サーボモーはご自身でご準備ください。

KXR-R2K ローバー型K（自律タイプ）をお持ちの方は以下の電子回路が搭載できます。

#### [B001] 電子回路セット(￥6,600.-税込、送料込み、講座参加者価格)

拡張ボード /IMU/サーボドライバー/サーボハブ/スイッチ/電源コネクター付き

![電子回路セット](pics/imu_servo_board.jpg)

KXR-R2B ローバー型B（操縦タイプ）をお持ちの方はケース付きセットに交換するだけでautoに変更できます。または新規に制作を考えている方はケース付きをご利用ください。

#### [B002] ケース付き電子回路セット(￥9,900.-税込、送料込み、講座参加者価格)

![ケース付き電子回路セット](pics/imu_servo_case.jpg)

ケースは以下のサイトのCpu_pico_case v49.stlとCpu_pico_cover v29.stlを3Dプリンターでプリントしたものです。自作できる方はご自身で製作してください。

[3Dプリンター用データ](https://github.com/nishibra/ROBO-ONE_Beginners_auto/blob/main/stl)

### お勧めの足回り

倒立伸子のサーボにはKRS-3300シリーズのすべてのサーボモーターを使用できると同時にバッテリー(Lipoバッテリー2セル/7.4Vなど)は自由に自己責任で使用できます。
サーボモータについては通常KRS-3301を使用しますが、倒立伸子で初段を目指すにはKRS3304-R2を使用します。KRS3301でも本講座は受講できます。
またバッテリーにLipoバッテリー2セル/7.4Vを使用する場合容量により大きさや形状が異なるため、それに対応すべくボディ形状を対応させるべく製作したVisionAI用のものを使うのが良いでしょう。

[VisionAIの足回り](https://github.com/nishibra/ROBO-ONE_Beginners_VisionAI/blob/main/pics_mech/body.jpg)

[VisionAIのgithub](https://github.com/nishibra/ROBO-ONE_Beginners_VisionAI/tree/main)

足回りの[3D-printerデータ](https://github.com/nishibra/ROBO-ONE_Beginners_VisionAI/tree/main/stl)は以下の3点です。自作できる方はご自身で製作してください。

- Body_V.stl
- Battery_cover.stl
- Wheel_V.stl

#### [B003] ボディとタイヤセット(￥3,850.-税込、送料込み、講座参加者価格)

![ボディとタイヤセット](pics/bodyParts.jpg)

#### ~~[B005] ボディとタイヤ+KRS3301(中古2個)組み立て済みセット(5セットのみ　￥4,950.-税込、送料込み、講座参加者価格)~~

![ボディとタイヤセット](https://github.com/nishibra/ROBO-ONE_Beginners_VisionAI/blob/main/pics_mech/body.jpg)

#### ~~[B004] KRS3304-R2 2個付き(3台のみ￥19,800.-税込、送料込み、講座参加者価格)~~

![KRS3304-R2 2個付きボディセット](pics/body.jpg)

[KRS3304-R2購入先例](https://www.amazon.co.jp/%E8%BF%91%E8%97%A4%E7%A7%91%E5%AD%A6-KRS-3304R2-ICS-03170/dp/B07L9R7RRZ/ref=sr_1_2?__mk_ja_JP=%E3%82%AB%E3%82%BF%E3%82%AB%E3%83%8A&crid=33GXWWQHG03G&dib=eyJ2IjoiMSJ9.LZUnOhAWhfCJK529DqYDRqmXrbQAtKx7jJ4YkE528QQ.BsNpjtyCu7rzeW5qvjg3ULSh65zp3afxTcH096B4XGU&dib_tag=se&keywords=krs3304r2&qid=1792827191&sprefix=krs3304r2%2Caps%2C197&sr=8-2&ufe=app_do%3Aamzn1.fos.35785624-70c4-44ae-a5c3-3f044f475d63)

#### [B006] アーム+KRS3301(中古2個)組み立て済みセット(3セットのみ　￥3,300.-税込、送料無料、講座参加者価格)

![アームセット](https://github.com/nishibra/ROBO-ONE_Beginners_VisionAI/blob/main/pics_mech/arm_set.jpg)

---
### 倒立伸子のサンプルプログラム
本講座の最終目的は倒立伸子を立たせることにあります。
倒立伸子を行うには以下の3つのプログラムをコピーしてinverted_pendulum.pyを走らせれば動きます。

self_valancedフォルダーに掲載しました。

- self_valanced/bno055_gm.py
- self_valanced/inverted_pendulum.py
- self_valanced/krs_driver_v2_1.py

動画も準備しましたのでご確認ください。

[バッテリーの搭載方法の動画](https://www.youtube.com/shorts/iMbI3NlN2XE)

[倒立伸子の起動の動画](https://www.youtube.com/shorts/-9KEfCPN4So)

[さくらさくらの動画](https://www.youtube.com/shorts/tJsVaGnLgdk)

近藤科学のKRC-5FHを使用する場合は以下のコードをご参照ください。

self_valanced/inverted_pendulum_5FH.py

[5FHで倒立伸子の動画](https://www.youtube.com/shorts/XOrGJ-T40ps)

倒立伸子のシミュレーションもできます。mujoco_simフォルダーをご参照ください。

[Mujocoで倒立伸子の動画](https://www.youtube.com/shorts/r22IGAXjX2I)

