"""Generates icon.ico for the .exe from the same drawing used by the tray icon."""
import app

img = app.make_icon_image().resize((256, 256))
img.save("icon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("icon.ico ok")
