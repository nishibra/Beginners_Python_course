# bno055.py - Simple MicroPython driver for BNO055
import time
import struct

class BNO055:
    # Register map
    BNO055_ADDRESS_A = 0x28
    BNO055_ADDRESS_B = 0x29
    
    OPR_MODE_ADDR = 0x3D
    MODE_CONFIG = 0x00
    MODE_NDOF = 0x0C
    
    EUL_DATA_X_LSB = 0x1A
    ACC_DATA_X_LSB = 0x08
    SYS_TRIGGER = 0x3F

    def __init__(self, i2c, address=0x28):
        self.i2c = i2c
        self.address = address
        self.init_sensor()

    def _write_reg(self, reg, value):
        self.i2c.writeto_mem(self.address, reg, bytes([value]))

    def _read_reg(self, reg, length):
        return self.i2c.readfrom_mem(self.address, reg, length)

    def init_sensor(self):
        # 1. Reset to Config Mode
        self._write_reg(self.OPR_MODE_ADDR, self.MODE_CONFIG)
        time.sleep(0.05)
        # 2. Reset system
        self._write_reg(self.SYS_TRIGGER, 0x20)
        time.sleep(0.7)
        # 3. Set to NDOF mode (Absolute Orientation)
        self._write_reg(self.OPR_MODE_ADDR, self.MODE_NDOF)
        time.sleep(0.05)

    def euler(self):
        """Returns (heading, roll, pitch) in degrees."""
        data = self._read_reg(self.EUL_DATA_X_LSB, 6)
        h, r, p = struct.unpack('<hhh', data)
        return (h / 16.0, r / 16.0, p / 16.0)

    def accelerometer(self):
        """Returns (x, y, z) acceleration in m/s^2."""
        data = self._read_reg(self.ACC_DATA_X_LSB, 6)
        x, y, z = struct.unpack('<hhh', data)
        return (x / 100.0, y / 100.0, z / 100.0)