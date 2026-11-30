# Serial通信とは

シリアル通信とは、伝送路を1本または少数使って、データを1ビットずつ順番に送受信する通信方式です。複数ビットを同時に送る「パラレル通信」と対比されます。

[1] (https://www.contec.com/jp/support/basic-knowledge/daq-control/serial-communicatin/)

[2] (https://ja.wikipedia.org/wiki/%E3%82%B7%E3%83%AA%E3%82%A2%E3%83%AB%E9%80%9A%E4%BF%A1)

[3] (https://emb.macnica.co.jp/articles/8191/)

主な特徴とメリット・デメリット

• 配線が少ない・低コスト：信号線が少なくて済むため、ケーブルや基板配線のコストとスペースを抑えられます。 [1] (https://tm-co.co.jp/expert-blog/oscilloscope-basics-of-serial-communication-a-basic-explanati/), [2] (https://www.contec.com/jp/support/basic-knowledge/daq-control/serial-communicatin/)
• 信号のずれが起きにくい：複数線を同時に使うパラレル通信で起きがちなビット間のタイミングずれ（スキュー）が少なく、高速化や長距離伝送に向いています。 [1] (https://emb.macnica.co.jp/articles/8191/), [2] (https://ja.wikipedia.org/wiki/%E3%82%B7%E3%83%AA%E3%82%A2%E3%83%AB%E9%80%9A%E4%BF%A1), [3] (https://tm-co.co.jp/expert-blog/oscilloscope-basics-of-serial-communication-a-basic-explanati/)
• デメリット：1ビットずつ順に送るため、通信方式や設定によっては一度に送れるデータ量が限られたり、プロトコルやボーレート設定が必要になったりします。 [1] (https://wa3.i-3-i.info/word1693.html), [2] (https://emb.macnica.co.jp/articles/8191/)

代表的な規格・方式

• UART / RS-232C / RS-485：マイコンとPC・センサの接続、産業機器や制御装置などで広く使われます。
• I²C / SPI：基板上のマイコンとセンサ、メモリ、小型ディスプレイなどの近距離通信によく使われます。
• USB：PCと周辺機器の接続など、身近な高速シリアル通信の代表例です。 [1] (https://qiita.com/umezawa_udom/items/2d98892d5b6ebebf0e46), [2] (https://techlabo.ryosan.co.jp/article/23102000_1024.html), [3] (https://www.youtube.com/watch?v=eOli_k_Z8JQ), [4] (https://www.contec.com/jp/support/basic-knowledge/daq-control/serial-communicatin/), [5] (https://emb.macnica.co.jp/articles/8191/)

主な用途・関連語

• 用途例：マイコンやIoT機器の制御、センサデータの取得、工場のFA機器・計測器との通信、PCと周辺機器の接続など。
• 関連語・言い換え：直列伝送、シリアル伝送、パラレル通信（対義語）、調歩同期（非同期式）など。 [1] (https://www.renesas.com/ja/support/engineer-school/mcu-programming-peripherals-03-serial-communication), [2] (https://www.contec.com/jp/support/basic-knowledge/daq-control/serial-communicatin/), [3] (https://qiita.com/umezawa_udom/items/2d98892d5b6ebebf0e46), [4] (https://techlabo.ryosan.co.jp/article/23102000_1024.html), [5] (https://emb.macnica.co.jp/articles/8191/), [6] (https://tm-co.co.jp/expert-blog/oscilloscope-basics-of-serial-communication-a-basic-explanati/)
より詳しい仕組みについては、コンテックのシリアル通信解説や「分かりそう」で「分からない」でも「分かった」気になれるIT用語辞典も参考になります。 [1] (https://www.contec.com/jp/support/basic-knowledge/daq-control/serial-communicatin/), [2] (https://wa3.i-3-i.info/word1693.html)
知りたい内容に合わせて、次のステップを選べます。
• 特定の規格（UART、I²C、SPI、RS-232C、USBなど）の違いや仕組み
• マイコンやPCでの具体的な使い方（配線、ボーレート設定、プログラム例）
• パラレル通信やネットワーク通信との詳しい比較
どの点について深掘りしたいか教えてください。






4.ロボットの設定

5.車輪を動かす
- 加減速する
- 距離を求める
- 30度ターンする

6.コントローラーの設定

7.アームについて

8.pid制御について

9.prompt例

注)Geminiにはパスワードなどセキュリティに関わる情報は出さないこと
