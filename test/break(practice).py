import sys

print("PYTHON FINAL PROJECT")
print("수업시간:", 60)
print("실행기:", sys.executable)

items = [{'product': 'pen', 'price': 1500}, 
         {'product': 'note', 'price': 8000}, 
         {'product': 'bag', 'price': 25000},
         {'product': 'book', 'price': 12000}, 
         {'product': 'eraser', 'price': 500}, 
         {'product': 'pencil', 'price': 2500}]

summary = sorted(items, key =lambda item: item['price'], reverse=True)


print(f"최고가 상품 : {summary[0]['product']}, 가격 {summary[0]['price']}:,원")
print(f"최저가 상품 : {summary[-1]['product']}, 가격 {summary[-1]['price']}:,원")
print(f"상위 TOP 3 : {summary[:3]}")

owned_items = ["book", "pen","pencil"]
wish_items = ["pen", "bag"]

print("보유 vs 관심 상품 비교")

print("보유 품목에만 있는 물품")
test = sorted(set(owned_items)-set(wish_items))
print(test)
print("--------------------------------")
print("관심 품목에만 있는 물품")
print(sorted(set(wish_items)-set(owned_items)))
print("--------------------------------")
print("공통으로 있는 물품")
print(sorted(set(owned_items)&set(wish_items))) 
print("--------------------------------")
print("모두 합친 물품")
print(sorted(set(owned_items)|set(wish_items))) 



import json
item_list = [{'product': 'pen', 'quantity': 5, 'price': 1500 }, 
         {'product': 'note', 'quantity': 3,'price': 8000}, 
         {'product': 'bag', 'quantity': 0,'price': 25000},
         {'product': 'book', 'quantity': 1,'price': 12000}, 
         {'product': 'eraser', 'quantity': 5,'price': 500}, 
         {'product': 'pencil', 'quantity': 3,'price': 2500}]

zero_list = [n for n in item_list if n['quantity'] <= 0]

print(zero_list)

profit_total = [n['price']*n['quantity'] for n in item_list if n['quantity'] > 0]
         
report = {str(i+1):v for i, v in enumerate(profit_total)}

text = json.dumps(report, ensure_ascii=False)
print(json.loads(text))
       




