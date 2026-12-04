from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.comments import Comment
D=[["麥味登 大直北安羅伯店",65,5,5,4.0],["帕帕麵店",90,4,8,4.3],["夫妻韓式",150,6,12,4.2],["小陳滷社 大直店",120,5,10,4.3],["十八鍋",250,5,20,4.4],["林文必涼麵",70,3,5,4.4],["東方泰國料理館",180,6,15,4.1],["蔦飼料",280,7,18,4.5],["麵匡匡拉麵食堂 大直實踐店",220,3,12,4.4],["pasta no30.",200,8,15,4.3],["I'm PASTA 大直店",210,6,15,4.2],["大直讚雞肉飯",85,5,6,4.2],["Pizza Rock 大直店",300,7,20,4.3],["花樂發大直店",100,6,8,4.0],["若鄰紅茶",50,3,4,4.2],["頂好速食",60,4,5,4.0],["轉角小麵店",75,5,7,4.3],["SUBWAY 大直店",130,7,6,3.9],["蛋白盒子 中山大直店",120,10,8,4.2],["包子商行",50,2,4,4.1],["張記烙餅舖 大直店",65,6,6,4.2],["摩斯漢堡 實踐大學店",130,3,8,4.0],["麥當勞 台北北安店",120,9,5,3.9],["SUKIYA 大直北安店",150,8,8,3.9],["芊松賀",160,6,12,4.1],["揚屋大眾日式料理",140,5,10,4.2],["大直肉圓",55,5,5,4.2],["麵屋技庵",230,8,15,4.4],["一風味",90,5,8,4.1],["實踐大學學生餐廳（自助餐）",85,2,3,3.8]]
wb=Workbook(); ws=wb.active; ws.title="店家資料"
H=["店名","平均價格(元)","步行時間(分)","出餐時間(分)","Google星等","資料來源/備註"]
ws.append(H)
for r in D: ws.append(r+["範例預估，請以實測取代"])
f=Font(name="Arial",size=11); blue=Font(name="Arial",size=11,color="0000FF")
for c in ws[1]:
    c.font=Font(name="Arial",bold=True,color="FFFFFF"); c.fill=PatternFill("solid",fgColor="D9602B"); c.alignment=Alignment(horizontal="center")
for row in ws.iter_rows(min_row=2):
    for c in row: c.font=blue if c.column in (2,3,4,5) else f
for col,w in zip("ABCDEF",[34,14,14,14,12,26]): ws.column_dimensions[col].width=w
ws.freeze_panes="A2"
ws["B1"].comment=Comment("餐點平均價格：一份主餐（含飲料/不含飲料請統一）","組員")
lg=wb.create_sheet("填寫說明")
for t in ["填寫說明","藍色數字＝請你們實際蒐集後填入的欄位（價格、步行、出餐、星等）。","目前數值為『範例預估』，不是真實資料；正式報告前務必換成實地／Google Maps 蒐集的資料。","平均價格：統一定義（例如一份主餐不含飲料），並記錄蒐集日期。","步行時間：從校門口步行到店家的分鐘數（Google Maps 查詢）。","出餐時間：尖峰（12:00 前後）現場或外送平台自取預估的備餐分鐘數。","Google 星等：記錄查詢日期，並在報告中註明。","新增店家：在『店家資料』表最下方接著填，欄位順序不要改。","範例列格式：麥味登 大直北安羅伯店 | 65 | 5 | 5 | 4.0"]:
    lg.append([t])
lg["A1"].font=Font(name="Arial",bold=True,size=13)
for r in lg.iter_rows(min_row=2):
    r[0].font=f
lg.column_dimensions["A"].width=95
wb.save("daZhi_restaurants.xlsx")
