#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time
import logging
import random
from datetime import datetime
import requests
import socket
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, WebDriverException
from tbselenium.tbdriver import TorBrowserDriver
from xvfbwrapper import Xvfb

# 退出码定义
EXIT_SUCCESS = 0      # 成功
EXIT_GENERAL = 1      # 一般错误
EXIT_TIMEOUT = 2      # 超时错误
EXIT_BROWSER = 3      # 浏览器错误
EXIT_PROXY = 4        # 代理错误(Tor)
EXIT_SETUP = 5        # 设置错误

# 简单日志设置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
log = logging.getLogger(__name__)

# 创建Chrome浏览器
def setup_chrome(timeout, extensions_path=None):
    opts = Options()
    opts.add_argument('--headless=new')
    opts.add_argument('--no-sandbox')
    opts.add_argument('--disable-dev-shm-usage')
    opts.add_argument('--window-size=1920,1080')
    opts.add_argument('--disable-gpu')
    
    # 基本反检测设置
    opts.add_argument('--disable-blink-features=AutomationControlled')
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option('useAutomationExtension', False)
    
    # 设置随机常见的User-Agent
    user_agents = [
        # Windows - Chrome
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36',
        
        # Windows - Edge
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0',
        
        # Windows - Firefox
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:119.0) Gecko/20100101 Firefox/119.0',
        
        # macOS - Chrome
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
        
        # macOS - Safari
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Safari/605.1.15',
        
        # macOS - Firefox
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:120.0) Gecko/20100101 Firefox/120.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:119.0) Gecko/20100101 Firefox/119.0',
        
        # Linux - Chrome
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        
        # Linux - Firefox
        'Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0',
        'Mozilla/5.0 (X11; Linux x86_64; rv:119.0) Gecko/20100101 Firefox/119.0',
        
        # Android - Chrome
        'Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.43 Mobile Safari/537.36',
        'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.6045.163 Mobile Safari/537.36',
        'Mozilla/5.0 (Linux; Android 13; SM-A536B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Mobile Safari/537.36',
        
        # iOS - Safari
        'Mozilla/5.0 (iPhone; CPU iPhone OS 17_1_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
        'Mozilla/5.0 (iPhone; CPU iPhone OS 16_6_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1',
        'Mozilla/5.0 (iPad; CPU OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
    ]
    selected_user_agent = random.choice(user_agents)
    opts.add_argument(f'--user-agent={selected_user_agent}')
    
    # 根据选择的UA判断浏览器和平台类型
    is_mobile = 'Android' in selected_user_agent or 'iPhone' in selected_user_agent or 'iPad' in selected_user_agent
    is_chrome = 'Chrome' in selected_user_agent
    is_firefox = 'Firefox' in selected_user_agent
    is_safari = 'Safari' in selected_user_agent and 'Chrome' not in selected_user_agent
    
    # 设置语言和Accept头
    langs = ['zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7', 
             'en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7', 
             'zh-CN,zh;q=0.9,en;q=0.8', 
             'en-US,en;q=0.9']
    
    selected_lang = random.choice(langs)
    opts.add_argument(f'--lang={selected_lang}')
    
    # 添加额外的HTTP头参数
    # 对于移动设备，设置不同的视口大小
    if is_mobile:
        mobile_sizes = ['360,640', '390,844', '414,896', '412,915', '428,926']
        opts.add_argument(f'--window-size={random.choice(mobile_sizes)}')
    
    # 额外的浏览器特性和设置
    prefs = {
        'credentials_enable_service': False,
        'profile.password_manager_enabled': False,
        'profile.default_content_setting_values.notifications': 2,
        'profile.default_content_settings.popups': 0,
        'profile.managed_default_content_settings.images': 1,  # 允许图片加载
        'profile.default_content_setting_values.cookies': 1,   # 允许Cookie
        'profile.cookie_controls_mode': 0,                     # 不阻止第三方Cookie
    }
    
    # 根据浏览器类型添加特定的首选项
    if is_chrome:
        prefs.update({
            'translate.enabled': False,  
            'translate_allowlists': {},
            'download.prompt_for_download': False,
            'download.default_directory': '/tmp',
        })
    elif is_firefox:
        
        opts.add_argument('--disable-extensions')

    
    # 应用首选项
    opts.add_experimental_option('prefs', prefs)
    
    # 加载扩展插件(如果提供了路径)
    if extensions_path and os.path.exists(extensions_path):
        try:
            # 如果是目录，尝试加载目录中的所有扩展
            if os.path.isdir(extensions_path):
                for item in os.listdir(extensions_path):
                    ext_path = os.path.join(extensions_path, item)
                    if os.path.isdir(ext_path):
                        opts.add_argument(f'--load-extension={ext_path}')
                        log.info(f"加载扩展: {ext_path}")
            # 如果是单个扩展目录
            else:
                opts.add_argument(f'--load-extension={extensions_path}')
                log.info(f"加载扩展: {extensions_path}")
        except Exception as e:
            log.warning(f"加载扩展失败: {e}")
    
    chrome_path = os.getenv('CHROME_PATH', '/usr/bin/chromium')
    driver_path = os.getenv('CHROMEDRIVER_PATH', '/usr/bin/chromedriver')
    
    srvc = Service(driver_path)
    opts.binary_location = chrome_path
    
    driver = webdriver.Chrome(service=srvc, options=opts)
    driver.set_page_load_timeout(timeout)
    
    # 添加通用请求头，使请求更真实
    driver.execute_cdp_cmd('Network.setExtraHTTPHeaders', {
        'headers': {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': selected_lang,
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'DNT': '1',  # 不跟踪
            'Upgrade-Insecure-Requests': '1',
            'sec-ch-ua': '"Google Chrome";v="120", "Chromium";v="120", "Not=A?Brand";v="24"',
            'sec-ch-ua-mobile': 'true' if is_mobile else 'false',
            'sec-ch-ua-platform': '"Android"' if 'Android' in selected_user_agent else 
                                  '"iOS"' if ('iPhone' in selected_user_agent or 'iPad' in selected_user_agent) else
                                  '"Windows"' if 'Windows' in selected_user_agent else
                                  '"macOS"' if 'Macintosh' in selected_user_agent else
                                  '"Linux"',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
        }
    })
    
    return driver

# 创建Tor浏览器
def setup_tor_browser(timeout, socks_port=None):
    tor_path = os.getenv('TBB_PATH', '/opt/tor-browser_en-US')
    
    if not os.path.exists(tor_path):
        raise Exception(f"找不到Tor浏览器: {tor_path}")
    

    log.info(f"初始化Tor浏览器: {tor_path}")
    
    driver = TorBrowserDriver(
        tbb_path=tor_path,
        tbb_logfile_path='/tmp/torbrowser.log'
    )
    
    try:
        driver.set_page_load_timeout(timeout)
    except:
        log.warning("无法设置Tor浏览器超时")
    
    return driver

# 模拟滚动
def scroll_page(driver):
    try:
        height = driver.execute_script("return document.body.scrollHeight")
        # 分几次随机滚动
        scroll_times = random.randint(2, 4)
        for i in range(scroll_times):
            pos = height * random.uniform(0.2, 0.8) * (i+1) / scroll_times
            driver.execute_script(f"window.scrollTo(0, {pos})")
            # 随机等待
            time.sleep(random.uniform(0.3, 1.5))
    except Exception as e:
        log.warning(f"滚动失败: {e}")

# 模拟人类行为
def simulate_human_behavior(driver):
    try:
        # 模拟页面滚动
        scroll_page(driver)
        
        # 随机鼠标移动和悬停(当非headless模式时有效)
        from selenium.webdriver.common.action_chains import ActionChains
        actions = ActionChains(driver)
        
        # 尝试查找并悬停在一些元素上
        try:
            # 寻找可能的交互元素
            potential_elements = driver.find_elements("tag name", "a")[:3]  # 限制数量
            potential_elements.extend(driver.find_elements("tag name", "button")[:2])
            
            # 随机选择1-2个元素进行交互
            interact_count = min(len(potential_elements), random.randint(1, 2))
            for _ in range(interact_count):
                if not potential_elements:
                    break
                    
                # 随机选择一个元素
                element = random.choice(potential_elements)
                potential_elements.remove(element)
                
                try:
                    # 移动到元素
                    actions.move_to_element(element).perform()
                    time.sleep(random.uniform(0.5, 1.5))
                    
                    # 极少情况下点击元素(约10%的概率)
                    if random.random() < 0.1:
                        # 不点击导致页面跳转的链接
                        href = element.get_attribute("href")
                        if not (href and (href.startswith("http") or href.startswith("www"))):
                            element.click()
                            time.sleep(random.uniform(0.5, 1.5))
                except:
                    continue
        except Exception as e:
            log.warning(f"元素交互失败: {e}")
            
        # 简单的随机停顿
        time.sleep(random.uniform(0.5, 2.0))
        
    except Exception as e:
        log.warning(f"模拟人类行为失败: {e}")

# 访问网站
def visit_site(url, use_tor, timeout, logfile, socks_port=None, extensions_path=None):
    start = datetime.now()
    log.info(f"开始访问: {url}" + (f" (通过Tor端口 {socks_port})" if use_tor and socks_port else ""))
    
    # 记录到文件
    with open(logfile, "a") as f:
        f.write(f"\n[{start.strftime('%H:%M:%S')}] 访问: {url}\n")
    
    # 准备浏览器
    display = None
    driver = None
    
    try:
        # Tor模式
        if use_tor:

            # if not check_tor(tor_port):
            #     error_msg = f"Tor代理不可用 (端口: {tor_port})"
            #     log.error(error_msg)
            #     with open(logfile, "a") as f:
            #         f.write(f"错误: {error_msg}\n")
            #     return EXIT_PROXY
            
            # 虚拟显示
            display = Xvfb(width=1280, height=800)
            display.start()
            
            try:
                # 使用Tor浏览器连接到系统Tor进程
                driver = setup_tor_browser(timeout)
            except Exception as e:
                if display:
                    display.stop()
                error_msg = f"Tor浏览器启动失败: {e}"
                log.error(error_msg)
                with open(logfile, "a") as f:
                    f.write(f"错误: {error_msg}\n")
                return EXIT_SETUP
        # 普通模式
        else:
            try:
                driver = setup_chrome(timeout, extensions_path)
            except Exception as e:
                error_msg = f"Chrome浏览器启动失败: {e}"
                log.error(error_msg)
                with open(logfile, "a") as f:
                    f.write(f"错误: {error_msg}\n")
                return EXIT_SETUP
        
        # 开始访问
        log.info(f"加载页面中...")
        driver.get(url)
        
        # 等待页面加载
        time.sleep(random.uniform(2.0, 4.0))
        
        # 模拟人类浏览行为
        simulate_human_behavior(driver)
        
        # 保存结果
        title = driver.title
        log.info(f"成功: {title}")
        with open(logfile, "a") as f:
            f.write(f"标题: {title}\n")
        
        return EXIT_SUCCESS
    
    except TimeoutException:
        error_msg = f"超时 ({timeout}秒)"
        log.error(error_msg)
        with open(logfile, "a") as f:
            f.write(f"错误: {error_msg}\n")
        return EXIT_TIMEOUT
    
    except WebDriverException as e:
        err = str(e).split('\n')[0]
        error_msg = f"浏览器错误: {err}"
        log.error(error_msg)
        with open(logfile, "a") as f:
            f.write(f"错误: 浏览器异常 - {err}\n")
        return EXIT_BROWSER
    
    except Exception as e:
        error_msg = f"未知错误: {e}"
        log.error(error_msg)
        with open(logfile, "a") as f:
            f.write(f"错误: {str(e)}\n")
        return EXIT_GENERAL
    
    finally:
        # 清理资源
        if driver:
            try:
                driver.quit()
            except:
                pass
            
        if display:
            try:
                display.stop()
            except:
                pass
        
        # 记录总用时
        end = datetime.now()
        duration = (end - start).total_seconds()
        log.info(f"完成 (用时{duration:.1f}秒)")
        with open(logfile, "a") as f:
            f.write(f"用时: {duration:.1f}秒\n")

# 主函数
def main():
    if len(sys.argv) < 4:
        print("用法: python selenium_browser.py <网址> <日志文件> <使用tor> [超时秒数] [socks端口] [扩展路径]")
        sys.exit(EXIT_GENERAL)
    
    url = sys.argv[1]
    log_file = sys.argv[2]
    use_tor = sys.argv[3].lower() in ('true', 'yes', '1', 'y')
    timeout = int(sys.argv[4]) if len(sys.argv) > 4 else 30
    socks_port = sys.argv[5] if len(sys.argv) > 5 else None
    extensions_path = sys.argv[6] if len(sys.argv) > 6 else None
    
    # 标记进程组，方便ptcpdump识别
    os.setpgrp()
    
    # 记录自己的PID，方便外部程序引用
    with open(f"{log_file}.pid", "w") as f:
        f.write(f"{os.getpid()}\n")
    
    # 执行访问
    exit_code = visit_site(url, use_tor, timeout, log_file, socks_port, extensions_path)
    sys.exit(exit_code)

# 程序入口
if __name__ == '__main__':
    main()
