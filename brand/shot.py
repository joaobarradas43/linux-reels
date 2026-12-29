from playwright.sync_api import sync_playwright
import sys
with sync_playwright() as p:
    b=p.chromium.launch(); 
    for f,w,h in (('logo',800,800),('banner',2560,1440)):
        g=b.new_page(viewport=dict(width=w,height=h)); g.goto(f'file:///root/w/f1/brand/{f}.html'); g.screenshot(path=f'/root/w/f1/brand/{f}.png' if f=='logo' else f'/root/w/f1/brand/{f}.jpg',**({} if f=='logo' else dict(type='jpeg',quality=92)))
