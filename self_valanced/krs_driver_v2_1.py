#!/usr/bin/env micropython
# Kondo KRS servo control program
# ver2 2025.4.6
# by T.Nishimura of AiRRC
# ver2.1 2027.12.11
from machine import Pin, I2C, UART
import time
#-------------------------
class KRSdriver():
  def __init__(self):
   #set serial
    self.con = UART(1, baudrate=1250000, tx=Pin(8), rx=Pin(9))
    #self.con = UART(1, baudrate=115200, tx=Pin(8), rx=Pin(9))
    self.con.init(bits=8, parity=0, stop=1,timeout=50)
#
    self.buf2=bytearray(2)
    self.buf3=bytearray(3)
    self.buf4=bytearray(4)
    time.sleep(0.2)
    print("Initialized")
#
  def current_set(self,sid,curr):
    self.buf3[0]=0xC0+sid #cmd+id
    self.buf3[1]=0x03
    self.buf3[2]=curr&0x1F
    self.con.write(self.buf3)
#
    buf_read=self.con.read(2)
    if buf_read is not None:
      if (len(buf_read)==2):
        val=buf_read[1]
        return(val)
      else:
        #print ("ID="+str(sid)+"read few")
        return (9998)
    else:
      #print ("ID="+str(sid)+"read none")
      return(9999)
#----------------------------
# set angle
  def set_position_ret(self,sid,t_pos):
    if(t_pos==0): #set free
      t_pos=0
    elif(t_pos>11500):
      t_pos=11500
    elif(t_pos<3500 ):
      t_pos=3500
  #
    self.buf3[0]=0x80+sid #cmd+id
    self.buf3[1]=(t_pos>>7)&0x7f
    self.buf3[2]=t_pos&0x7f
    self.con.write(self.buf3)
    
    buf_read=self.con.read(3)
    if buf_read is not None:
      #print(len(buf_read))
      if (len(buf_read)==3):
        val=buf_read[2]+(buf_read[1]<<7)
        return(val)
      else:
        #print ("ID="+str(sid)+" read few="+str(len(buf_read)))
        return (9998)
    else:
      print ("ID="+str(sid)+" read none")
      return(9999)
#-----------------------------
# set angle by slave mode
  def set_position(self,sid,t_pos):
# 
    if(t_pos==0): #set free
      t_pos=0
    elif(t_pos>11500):
      t_pos=11500
    elif(t_pos<3500 ) :
      t_pos=3500
  #
    self.buf3[0]=0x80+sid #cmd+id
    self.buf3[1]=(t_pos>>7)&0x7f
    self.buf3[2]=t_pos&0x7f
  # write
    self.con.write(self.buf3)
#------------------------
# read angle at free condition
  def read_position_set_free(self,sid):
    position=self.set_position_ret(sid,0)
    return position
#--------------------------
# read any condition
  def read_position(self,sid):  #from ics3.6
    self.buf2[0]=0xA0+sid #cmd+id
    self.buf2[1]=0x05 #angle
    self.con.write(self.buf2)
    #time.sleep(0.001)
    buf_read=self.con.read(4)
    if buf_read is not None:
      if (len(buf_read)==4):
        val=buf_read[3]|(buf_read[2]<<7)
        return(val)
      else:
        #print ("ID="+str(sid)+" read few")
        #print ("ID="+str(sid)+" set few="+str(len(buf_read)))
        return (9998)
    else:
      print ("ID="+str(sid)+" read none")
      return (9999)
# set ID
  def id_read(self):
    self. buf4[0]=0xFF
    self. buf4[1]=0x00
    self.buf4[2]=0x00
    self.buf4[3]=0x00
    self.con.write(self.buf4)
    buf_read=self.con.read(1)
    if (len(buf_read)==1):
      val=(buf_read[0])&0x1f
      return(val)
    else:
      print ("ID read error")
      return(99)
# set ID 0-31
  def id_set(self,sid):
    cmd1=sid&0x1f 
    cmd=0xE0+cmd1
    self.buf4[0]=cmd    #cmd+id
    self.buf4[1]=0x01
    self.buf4[2]=0x01
    self.buf4[3]=0x01
    self.con.write(self.buf4)
    #time.sleep(0.005)
    buf_read=self.con.read(1)
    if (len(buf_read)==1):
      val=(buf_read[0])&0x1f
      return(val)
    else:
      print ("IDS read error")
      return(99)
#
  def read_memory(self,sid): #2->66
    print("read_memory")
    cmd1=sid&0x1f #sid 0-31
    cmd=0xA0+cmd1
    self.buf2[0]=cmd    #cmd+id
    self.buf2[1]=0x00
    self.con.write(self.buf2)
    #
    buf_read=self.con.read(66) #2-66byte
    #print (len(buf_read))
    if (len(buf_read)==66):
      return(buf_read)
    else:
      print ("memory read error")
      return(99)
    #
  def write_memory(self,sid,write_buf):#3-
    print("write memory ")
    cmd1=sid&0x1f #sid 0-31
    cmd=0xC0+cmd1
    write_buf[0]=cmd    #cmd+id
    write_buf[1]=0x00   #EEPROM
    self.con.write(write_buf)
    
    time.sleep(1)
    #
    buf_read=self.con.read() #2-66byte
    
    #print (len(buf_read))
    if (len(buf_read)==2):
      return(buf_read)
    else:
      print ("memory read error")
      return(99)
      
  #def set_baud(self,baud):
  #    print(" ")
# get button data of KRC-5FH #id= 31
  def get_5fh(self):
    # 受信バッファの残留データをクリア
    while self.con.any():
      self.con.read()

    self.buf4[0] = 0xBF
    self.buf4[1] = 0x7F
    self.buf4[2] = 0x00
    self.buf4[3] = 0x02
    self.con.write(self.buf4)

    # 8バイトちょうど読み取ることでタイムアウト待ち(50ms)を回避
    buf_read = self.con.read(8)
    time.sleep(0.009)
    if buf_read is not None and len(buf_read) == 8:
      b1 = (buf_read[4] << 8) | buf_read[5]
      b2 = (buf_read[6] << 8) | buf_read[7]
      return b1, b2
    else:
      print("5FH read error")
      return 0, 0      
# get buttan data of KRS-5FH #id= 31
  def get_5fh0(self):
    #print("read button")
    temp=bytearray(4)
    self.buf4[0]=0xbf 
    self.buf4[1]=0x7f
    self.buf4[2]=0x00
    self.buf4[3]=0x02
    self.con.write(self.buf4)
    buf_read=self.con.read(12)
    time.sleep(0.008)
    #print(buf_read)
    if (len(buf_read)==8):
      temp[0]=(buf_read[4])
      temp[1]=(buf_read[5])
      b1=temp[1]|(temp[0]<<8)
      temp[0]=(buf_read[6])
      temp[1]=(buf_read[7])
      b2=temp[1]|(temp[0]<<8)
      return b1,b2
    else:
      print ("5FH read error")
      return 0,0
#---------------------------------    
#
def axis4():
  print(1,"=",krs.read_position(1))
  print(2,"=",krs.read_position(2))
  print(3,"=",krs.read_position(3))
  print(4,"=",krs.read_position(4))
  #Arm
  krs.set_position_ret(3,6250)
  krs.set_position_ret(4,7500)
  #直進
  krs.set_position_ret(1,7400)
  krs.set_position_ret(2,7600)
  time.sleep(0.3)
  #回転
  krs.set_position_ret(1,7600)
  krs.set_position_ret(2,7600)
  time.sleep(0.3)
  #stop
  krs.set_position_ret(1,7500)
  krs.set_position_ret(2,7500)
  time.sleep(0.3)
  #free
  krs.read_position_set_free(1)
  krs.read_position_set_free(2)
  krs.read_position_set_free(3)
  krs.read_position_set_free(4)  
#
def axis2():
  for i in range(5):  
    id=1
    ppp=krs.set_position_ret(id,7400)
    ppp=krs.set_position_ret(id+1,7400)
    time.sleep(0.3)
    print(ppp)
    ppp=krs.set_position_ret(id,7600)
    ppp=krs.set_position_ret(id+1,7600)
    time.sleep(0.3)
    print(ppp)
  krs.read_position_set_free(id)
  krs.read_position_set_free(id+1)
#
def axis1():
  for i in range(5):  
    id=1
    ppp=krs.set_position_ret(id,7000)
    time.sleep(0.5)
    print(ppp)
    ppp=krs.set_position_ret(id,8000)
    time.sleep(0.5)
    print(ppp)
  krs.read_position_set_free(id)
#
def krc_5fh():  # KRC-5FH
  while(1):
    a,b=krs.get_5fh()
    aa=f'{a:#016b}'
    bb=f'{b:#016b}'
    print(aa,bb)
    print(a,b)
    time.sleep(0.002)
#------------------------
if __name__ == '__main__':
  print('Start KRS Test')
  krs=KRSdriver()
  axis4()
  #krc_5fh() # KRC-5FH
