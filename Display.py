import LCD1602
import time

# 初始化LCD
def init_lcd(addr=0x27, backlight=1):
    if not LCD1602.init(addr, backlight):
        print("LCD初始化失败，请检查连接！")
        return False
    return True

# 在LCD上显示文字
def display_on_lcd(text, line=0):
    clear_lcd()
    if line not in [0, 1]:
        return
    LCD1602.write(0, line, text)

# 清除LCD显示
def clear_lcd():
    LCD1602.clear()

