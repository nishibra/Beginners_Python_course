# Prompt例
注)Geminiにはパスワードなどセキュリティに関わる情報は出さないこと

- uart = UART(1, baudrate=1250000, tx=Pin(8), rx=Pin(9), bits=8, parity=0, stop=1) でID=2のKRS3301サーボを使って音楽さくらさくらを奏でてください。シリアルモード、回転モードで回転数で音階を作ってください。

- bling bang bang bornを同様に奏でてください。

- KRSサーボのICS3.6のEEPROM一括設定プログラム (MicroPython)を作成してください。
  (注意)サーボモータの動作がおかしくなることがあります。使い古しのサーボで実験してください。


