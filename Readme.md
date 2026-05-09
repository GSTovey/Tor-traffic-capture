# Tor 网络流量捕获工具

## 目录结构
```
/
├── Dockerfile-tor              # Docker 镜像构建文件  
├── docker-compose.yml          # Docker 容器配置  
├── start_capture.sh            # 主要抓包逻辑脚本  
├── selenium_browser.py         # Python 自动化浏览器脚本  
├── torrc                       # Tor 配置文件  
├── clearnet.conf               # 明网站点列表  
├── darknet.conf                # 暗网站点列表  
├── geckodriver                 # Firefox 浏览器驱动  
├── tor-browser/                # Tor Browser 目录 
├── pcap/                       # 存储 PCAP 文件目录  
│   ├── clearnet/               # 明网 PCAP 文件  
│   └── darknet/                # 暗网 PCAP 文件  
└── logs/                       # 日志文件目录  
```

## 工作流程

### 明网捕获流程
1. 从 `clearnet.conf` 读取 URL 列表  
2. 为每个尝试的 URL：
   - 启动 `tcpdump` 捕获网络流量  
   - 使用 `Selenium + Chrome` 访问目标网站  
   - 访问成功后保存 PCAP 文件和日志  
   - 如果失败，尝试下一个 URL  
3. 按照配置的最大数量限制收集（start_capture.sh中配置）  
4. 数据存储位置：`/data/clearnet/1/1.pcap`  

### 暗网捕获流程
1. 从 `darknet.conf` 读取 URL 列表  
2. 为每个尝试的 URL：
   - 启动 Tor 服务并等待连接建立  
   - 启动 `tcpdump` 捕获网络流量  
   - 使用 `tbSelenium + Tor Browser` 访问目标网站  
   - 访问成功后保存 PCAP 文件和日志  
   - 访问结束后关闭 Tor 服务  
   - 如果失败，尝试下一个 URL  
3. 按照配置的最大数量限制收集（start_capture.sh中配置）  
4. 数据存储位置：`/data/darknet/1/1.pcap`  
   
### 使用方法
./DockerBegin.sh

### 注意
1. 每个访问成功的网址会在clearnet或darknet中创建一个对应编号的文件夹，文件夹中保存访问的pcap文件和日志
2. 对于访问失败的网址，系统会跳过当前网址但是保留这个编号，把下一个访问成功的网址的内容保存进来。例如：3号网址访问失败4号成功，则clearnet中的3号文件夹存3.log和3.pcap其实是4号网址的数据。

