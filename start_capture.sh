#!/bin/bash

SITES_CLEARNET="/etc/tor/clearnet.conf"
SITES_DARKNET="/etc/tor/darknet.conf"
MAX_CLEARNET=10000
MAX_DARKNET=600

# 浏览器退出码
BROWSER_SUCCESS=0
BROWSER_GENERAL=1
BROWSER_TIMEOUT=2
BROWSER_ERROR=3
BROWSER_PROXY=4
BROWSER_SETUP=5

# 日志配置
mkdir -p "/data/logs"
SYSTEM_LOG="/data/logs/system.log"
ERROR_LOG="/data/logs/errors.txt"
exec 1> >(tee -a "$SYSTEM_LOG")
exec 2> >(tee -a "$SYSTEM_LOG" >&2)

# 检查tcpdump是否可用
command -v tcpdump >/dev/null || { echo "[错误] tcpdump 未安装" | tee -a "$ERROR_LOG"; exit 1; }

echo "tcpdump版本: $(tcpdump --version | head -n1)"

INTERFACE=$(ip -o -4 addr show | awk '!/ lo / {print $2; exit}')
[ -z "$INTERFACE" ] && { echo "[错误] 找不到网络接口" | tee -a "$ERROR_LOG"; exit 1; }

echo "使用网络接口: $INTERFACE"

check_tor_conf() {
  echo "验证Tor配置..."
  tor --verify-config -f /etc/tor/torrc || { echo "[错误] Tor配置错误" | tee -a "$ERROR_LOG"; return 1; }
  echo "Tor配置验证通过"
}

start_capture() {
  local url_id="$1"
  local target_id="$2"
  local url="$3"
  local type="$4"
  local base="/data/$type"
  local temp="$base/tmp_$url_id"
  local dest="$base/$target_id"
  local log="$temp/temp.log"
  local pcap="$temp/temp.pcap"
  local bootstrapped_log=""

  rm -rf "$temp" && mkdir -p "$temp"

  echo "[$type] 正在抓包: $url (ID: $url_id)" | tee -a "$log"

  tcpdump -i "$INTERFACE" -s 0 -w "$pcap" -U -nn tcp &
  local dump_pid=$!
  sleep 1

  if ! ps -p $dump_pid > /dev/null; then
    echo "[错误] tcpdump启动失败" | tee -a "$ERROR_LOG"
    return 1
  fi

  if [ "$type" = "darknet" ]; then
    echo "[Tor] 启动中..." | tee -a "$log"
    # 在启动Tor前清空或记录当前日志文件行数
    > /var/log/tor/notices.log
    tor -f /etc/tor/torrc --Log "notice file /var/log/tor/notices.log" &
    TOR_PID=$!
    sleep 2
  fi

  echo "启动浏览器访问: $url" | tee -a "$log"
  python3 /etc/tor/selenium_browser.py "$url" "$log" "$([ "$type" = "darknet" ] && echo true || echo false)" "15"
  local browser_status=$?

  # 浏览器结束后停止抓包
  if ps -p $dump_pid > /dev/null 2>&1; then
    kill -SIGTERM $dump_pid
    sleep 1
    wait $dump_pid 2>/dev/null || true
  fi


  if [ "$type" = "darknet" ]; then
    # 获取 Bootstrapped 日志 
    bootstrapped_log=$(cat /var/log/tor/notices.log | grep "Bootstrapped")
    
    # 终止Tor进程和引导进程
    kill -9 $TOR_PID 2>/dev/null || true
    echo "[Tor] Tor进程已清理" | tee -a "$log"
  fi

  if [ $browser_status -ne 0 ]; then
    echo "[错误] 浏览器访问失败 ($browser_status): $url" | tee -a "$ERROR_LOG"
    rm -rf "$temp"
    return 1
  fi

  if [ ! -s "$pcap" ]; then
    echo "[警告] pcap为空: $url" | tee -a "$ERROR_LOG"
    rm -rf "$temp"
    return 1
  fi

  mkdir -p "$dest"

  # 获取标题和用时
  local title=$(grep "标题:" "$log" | sed 's/标题: //')
  local duration=$(grep "用时:" "$log" | sed 's/用时: //')

  # 记录清理后的信息
  echo "URL: $url" > "$dest/$target_id.log"

  # 如果是暗网，记录 Bootstrapped 日志
  if [ "$type" = "darknet" ] && [ -n "$bootstrapped_log" ]; then
    echo "Bootstrapped日志: $bootstrapped_log" >> "$dest/$target_id.log"
  fi

  # 记录标题和用时
  echo "标题: $title" >> "$dest/$target_id.log"
  echo "用时: $duration" >> "$dest/$target_id.log"

  mv "$pcap" "$dest/$target_id.pcap"

  # 成功后清理临时文件夹
  rm -rf "$temp"

  echo "[$type] 成功访问并捕获: $url -> $dest" | tee -a "$SYSTEM_LOG"
  return 0
}

process_urls() {
  local file="$1"
  local type="$2"
  local max_count="$3"

  echo "== 开始处理 $type =="
  local urls=( $(grep -vE '^#|^$' "$file" | sed -E 's/^[0-9]+\.\s+//') )
  local count=0
  local url_id=1

  for url in "${urls[@]}"; do
    [ $count -ge $max_count ] && break
    start_capture "$url_id" "$((count+1))" "$url" "$type" && count=$((count+1))
    url_id=$((url_id+1))
    if command -v bc >/dev/null 2>&1; then
      progress=$(echo "scale=2; $count*100/$max_count" | bc)
      echo "[$type] 当前进度: $count/$max_count (${progress}%)" | tee -a "$SYSTEM_LOG"
    else
      echo "[$type] 当前进度: $count/$max_count" | tee -a "$SYSTEM_LOG"
    fi
  done
  echo "== $type 处理完成: $count/$max_count =="
}

echo "=== 脚本启动: $(date) ==="
check_tor_conf || exit 1

process_urls "$SITES_CLEARNET" "clearnet" $MAX_CLEARNET
process_urls "$SITES_DARKNET" "darknet" $MAX_DARKNET

echo "=== 所有任务完成 ==="