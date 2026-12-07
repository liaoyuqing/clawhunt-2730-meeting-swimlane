from PIL import Image
img = Image.open('diagram/swimlane-meeting-room.png')
img.crop((1700, 3080, 2400, 3300)).resize((910, 286)).save('docs/checks/tmp-s29.png')
print('ok')