import re

text = "Server IPs: 192.168.1.1 and 10.0.0.254"
octet = r'(?:25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])'
pattern = rf'(?<![\d.])(?:{octet}\.){{3}}{octet}(?![\d.])'
print(re.findall(pattern, text))