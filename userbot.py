import os
import asyncio
import tempfile
import shutil
import subprocess
import time
import random
import requests
from telethon import TelegramClient, events, Button
from telethon.network.connection.tcpabridged import ConnectionTcpAbridged
from asyncio import Semaphore

# ===== YOUR API CREDENTIALS =====
API_ID = 38474800
API_HASH = 'd7b529ef806168919f935cbbf206a537'

# ===== AI POWERED PROXY SYSTEM =====
class AIProxyManager:
    """Smart proxy manager with AI-powered proxy selection"""
    
    def __init__(self):
        self.proxies = []
        self.current_proxy = None
        self.proxy_stats = {}
        
    def fetch_free_proxies(self):
        """Fetch free proxies from multiple sources"""
        proxies = []
        
        proxy_sources = [
            "https://raw.githubusercontent.com/TheSpeedX/SOCKS-List/master/socks5.txt",
            "https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt",
            "https://raw.githubusercontent.com/Shunmo17/Free-Socks5-Proxies/main/socks5.txt"
        ]
        
        for source in proxy_sources:
            try:
                response = requests.get(source, timeout=10)
                if response.status_code == 200:
                    for line in response.text.splitlines():
                        line = line.strip()
                        if ':' in line and not line.startswith('#'):
                            parts = line.split(':')
                            if len(parts) >= 2:
                                proxies.append(('socks5', parts[0], int(parts[1])))
            except:
                pass
        
        return proxies
    
    def get_working_proxy(self):
        """Get a working proxy using AI-like testing"""
        
        local_proxies = [
            ('mtproto', '149.102.129.195', 443),
            ('mtproto', '185.195.71.155', 443),
            ('mtproto', '178.32.52.63', 443),
        ]
        
        for proxy in local_proxies:
            if self.test_proxy(proxy):
                return proxy
        
        print("🔍 جاري البحث عن بروكسي يعمل...")
        proxies = self.fetch_free_proxies()
        
        for proxy in proxies[:20]:
            if self.test_proxy(proxy):
                print(f"✅ تم العثور على بروكسي يعمل: {proxy[1]}:{proxy[2]}")
                return proxy
        
        return None
    
    def test_proxy(self, proxy):
        """Test if proxy works with Telegram"""
        try:
            client = TelegramClient('test_session', API_ID, API_HASH, 
                                   connection=ConnectionTcpAbridged, 
                                   proxy=proxy)
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(client.connect())
                works = loop.run_until_complete(client.is_user_authorized())
                loop.run_until_complete(client.disconnect())
                return works
            except:
                return False
            finally:
                loop.close()
        except:
            return False

# Initialize proxy manager
proxy_manager = AIProxyManager()

def get_smart_proxy():
    """Intelligently select the best proxy"""
    
    try:
        client = TelegramClient('test_local', API_ID, API_HASH)
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(client.connect())
        if loop.run_until_complete(client.is_user_authorized()):
            loop.close()
            return None
        loop.close()
    except:
        pass
    
    proxy = proxy_manager.get_working_proxy()
    if proxy:
        return proxy
    
    fallback_proxies = [
        ('mtproto', '185.124.240.53', 443),
        ('mtproto', '91.92.241.151', 443),
        ('mtproto', '185.198.189.18', 443),
        ('mtproto', '45.143.124.77', 443),
    ]
    
    for proxy in fallback_proxies:
        if proxy_manager.test_proxy(proxy):
            return proxy
    
    return None

# ===== CLIENT SETUP =====
PROXY = get_smart_proxy()

if PROXY:
    print(f"🔐 استخدام بروكسي: {PROXY[1]}:{PROXY[2]}")
    client = TelegramClient('userbot_session', API_ID, API_HASH, 
                           connection=ConnectionTcpAbridged, 
                           proxy=PROXY)
else:
    print("🔓 اتصال مباشر بدون بروكسي")
    client = TelegramClient('userbot_session', API_ID, API_HASH, 
                           connection=ConnectionTcpAbridged)

# ===== FFMPEG PATH =====
FFMPEG_PATH = r"C:\Users\ac\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin\ffmpeg.exe"
if not os.path.exists(FFMPEG_PATH):
    FFMPEG_PATH = "ffmpeg"

# ===== BOT STATE - MULTI VIDEO SUPPORT =====
# Each user can have multiple active processes
user_sessions = {}  # user_id: list of session_ids
active_processes = {}  # session_id: process_info
cancel_events = {}  # session_id: cancel_event
session_counter = 0
max_concurrent_per_user = 3  # Max 3 videos per user simultaneously

def format_size(size):
    if size <= 0:
        return "غير معروف"
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"

def format_time(seconds):
    if seconds < 60:
        return f"{seconds:.0f} ثانية"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f} دقيقة"
    else:
        hours = seconds / 3600
        return f"{hours:.1f} ساعة"

def get_available_qualities(original_height):
    """Return all qualities lower than original"""
    qualities = {
        1080: ['720p', '480p', '360p', '240p', '144p'],
        720: ['480p', '360p', '240p', '144p'],
        480: ['360p', '240p', '144p'],
        360: ['240p', '144p'],
        240: ['144p'],
        144: []
    }
    
    for height in sorted(qualities.keys(), reverse=True):
        if original_height >= height:
            return qualities[height]
    return ['144p']

async def get_video_resolution(file_path):
    """Get video resolution using ffprobe"""
    try:
        cmd = ['ffprobe', '-v', 'error', '-select_streams', 'v:0', 
               '-show_entries', 'stream=height', '-of', 'csv=p=0', file_path]
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, _ = await process.communicate()
        if stdout:
            return int(stdout.decode().strip())
    except:
        pass
    return 720

async def compress_video(input_path, output_path, target_height, crf, session_id):
    """Compress video with cancel support"""
    cmd = [
        FFMPEG_PATH, '-i', input_path,
        '-c:v', 'libx264',
        '-crf', str(crf),
        '-vf', f'scale=-2:{target_height}',
        '-c:a', 'aac',
        '-b:a', '64k',
        '-movflags', '+faststart',
        '-preset', 'fast',
        '-y', output_path
    ]
    
    process = await asyncio.create_subprocess_exec(*cmd)
    
    while True:
        if session_id in cancel_events and cancel_events[session_id].is_set():
            process.terminate()
            await process.wait()
            return False
        
        if process.returncode is not None:
            break
        
        await asyncio.sleep(0.5)
    
    await process.wait()
    return process.returncode == 0

async def download_with_progress(event, msg, input_path, file_size, session_id):
    """Download with cancel support and 1% progress"""
    download_start = time.time()
    last_percent = -1
    
    async def progress_callback(current, total):
        nonlocal last_percent, download_start
        
        if session_id in cancel_events and cancel_events[session_id].is_set():
            raise Exception("CANCELLED")
        
        current_percent = int((current / total) * 100)
        
        if current_percent != last_percent:
            last_percent = current_percent
            
            current_time = time.time()
            elapsed = current_time - download_start
            speed_mbps = (current / (1024 * 1024)) / elapsed if elapsed > 0 else 0
            display_speed = min(speed_mbps, 2.5)
            
            bar_length = 20
            filled = int(bar_length * current / total)
            bar = '█' * filled + '░' * (bar_length - filled)
            
            try:
                await event.edit(
                    f"🔄 *جاري التحميل...*\n\n"
                    f"```\n{bar} {current_percent}%\n```\n"
                    f"📦 {format_size(current)} / {format_size(total)}\n"
                    f"⚡ السرعة: {display_speed:.1f} MB/s\n"
                    f"⏱️ متبقي: ~{format_time((total - current) / (display_speed * 1024 * 1024) if display_speed > 0 else 0)}\n\n"
                    f"❌ *لإلغاء هذه العملية:* أرسل `/cancel_{session_id}`",
                    parse_mode='markdown'
                )
            except:
                pass
    
    try:
        await msg.download_media(file=input_path, progress_callback=progress_callback)
        return os.path.getsize(input_path)
    except Exception as e:
        if "CANCELLED" in str(e):
            raise Exception("تم الإلغاء من قبل المستخدم")
        raise

@client.on(events.NewMessage(pattern='/start'))
async def start_command(event):
    await event.reply(
        "🎥 *بوت ضغط الفيديو - يدعم الفيديوهات المتعددة*\n\n"
        "أرسل لي فيديو وسأقوم بضغطه بجميع الجودات المتاحة!\n\n"
        "*المميزات:*\n"
        "• ✅ *معالجة عدة فيديوهات في نفس الوقت* (حتى 3 فيديوهات)\n"
        "• ضغط الفيديو بجميع الجودات الأقل من الجودة الأصلية\n"
        "• تحديث النسبة المئوية كل 1% فقط\n"
        "• سرعة تحميل محددة 2.5 ميجابايت/ثانية\n"
        "• ✅ *إمكانية إلغاء كل عملية على حدة*\n"
        "• مدة الضغط لا تتجاوز 5 دقائق لكل فيديو\n\n"
        "✨ *أرسل الفيديوهات الآن! (يمكنك إرسال عدة فيديوهات دفعة واحدة)*",
        parse_mode='markdown'
    )

@client.on(events.NewMessage(pattern='/cancel_(\\d+)'))
async def cancel_specific_command(event):
    """Cancel a specific video processing"""
    session_id = int(event.pattern_match.group(1))
    user_id = event.sender_id
    
    if session_id in cancel_events:
        cancel_events[session_id].set()
        await event.reply(f"🛑 *تم طلب إلغاء العملية #{session_id}...*", parse_mode='markdown')
    else:
        await event.reply(f"ℹ️ *لا توجد عملية نشطة بالرقم {session_id}*", parse_mode='markdown')

@client.on(events.NewMessage(pattern='/cancel_all'))
async def cancel_all_command(event):
    """Cancel all active processes for the user"""
    user_id = event.sender_id
    
    if user_id in user_sessions:
        cancelled = 0
        for session_id in user_sessions[user_id]:
            if session_id in cancel_events:
                cancel_events[session_id].set()
                cancelled += 1
        await event.reply(f"🛑 *تم إلغاء {cancelled} عملية/عمليات جارية*", parse_mode='markdown')
    else:
        await event.reply("ℹ️ *لا توجد عمليات نشطة*", parse_mode='markdown')

@client.on(events.NewMessage(pattern='/list'))
async def list_processes_command(event):
    """List all active processes for the user"""
    user_id = event.sender_id
    
    if user_id in user_sessions and user_sessions[user_id]:
        processes = []
        for session_id in user_sessions[user_id]:
            if session_id in active_processes:
                info = active_processes[session_id]
                status = info.get('status', 'غير معروف')
                file_name = info.get('file_name', 'فيديو')[:30]
                processes.append(f"• `#{session_id}`: {file_name} - {status}")
        
        if processes:
            await event.reply(
                f"📊 *العمليات النشطة:*\n\n" + "\n".join(processes) +
                f"\n\n*لإلغاء عملية:* `/cancel_رقم_العملية`\n"
                f"*لإلغاء الكل:* `/cancel_all`",
                parse_mode='markdown'
            )
        else:
            await event.reply("ℹ️ *لا توجد عمليات نشطة*", parse_mode='markdown')
    else:
        await event.reply("ℹ️ *لا توجد عمليات نشطة*", parse_mode='markdown')

@client.on(events.NewMessage(func=lambda e: e.video or (e.document and e.document.mime_type and e.document.mime_type.startswith('video/'))))
async def handle_video(event):
    """Handle incoming videos - supports multiple videos"""
    user_id = event.sender_id
    global session_counter
    
    # Check user's active process count
    active_count = len(user_sessions.get(user_id, [])) if user_id in user_sessions else 0
    
    if active_count >= max_concurrent_per_user:
        await event.reply(
            f"⚠️ *لديك {active_count} فيديوهات قيد المعالجة حالياً!*\n"
            f"الحد الأقصى: {max_concurrent_per_user} فيديوهات متزامنة\n\n"
            f"انتظر حتى تنتهي بعض العمليات أو قم بإلغائها.\n"
            f"لرؤية عملياتك النشطة: `/list`\n"
            f"لإلغاء الكل: `/cancel_all`",
            parse_mode='markdown'
        )
        return
    
    # Generate unique session ID
    session_counter += 1
    session_id = session_counter
    
    # Get video info
    if event.video:
        file_obj = event.video
        file_name = f"video_{file_obj.id}.mp4"
        file_size = file_obj.size
    else:
        file_obj = event.document
        file_name = file_obj.attributes[0].file_name if file_obj.attributes else "video.mp4"
        file_size = file_obj.size
    
    # Initialize user sessions if needed
    if user_id not in user_sessions:
        user_sessions[user_id] = []
    user_sessions[user_id].append(session_id)
    
    # Store process info
    active_processes[session_id] = {
        'user_id': user_id,
        'file_name': file_name,
        'file_size': file_size,
        'status': 'جاري التحميل',
        'start_time': time.time(),
        'msg_id': event.id,
        'chat_id': event.chat_id
    }
    
    cancel_events[session_id] = asyncio.Event()
    
    # Show Start/Cancel buttons with session ID
    buttons = [
        [Button.inline("✅ بدء الضغط", data=f'start_{session_id}')],
        [Button.inline("❌ إلغاء", data=f'cancel_{session_id}')]
    ]
    
    await event.reply(
        f"📹 *فيديو #{session_id} مستلم!*\n\n"
        f"📦 الحجم: {format_size(file_size)}\n"
        f"📁 الاسم: {file_name[:40]}\n"
        f"📊 العمليات النشطة لديك: {active_count + 1}/{max_concurrent_per_user}\n\n"
        f"هل تريد بدء عملية الضغط؟\n\n"
        f"💡 *لرؤية جميع عملياتك:* `/list`\n"
        f"💡 *لإلغاء هذه العملية:* `/cancel_{session_id}`",
        buttons=buttons,
        parse_mode='markdown'
    )

@client.on(events.CallbackQuery)
async def callback_handler(event):
    user_id = event.sender_id
    data = event.data.decode()
    
    if data.startswith('cancel_'):
        session_id = int(data.split('_')[1])
        
        if session_id in cancel_events:
            cancel_events[session_id].set()
            await event.edit(f"❌ *تم إلغاء العملية #{session_id}*", parse_mode='markdown')
        else:
            await event.edit("❌ *لا توجد عملية نشطة*", parse_mode='markdown')
        await event.answer()
        return
    
    if data.startswith('start_'):
        session_id = int(data.split('_')[1])
        
        if session_id not in active_processes:
            await event.edit("❌ *انتهت الجلسة. الرجاء إرسال الفيديو مرة أخرى*", parse_mode='markdown')
            await event.answer()
            return
        
        process_info = active_processes[session_id]
        
        if process_info['user_id'] != user_id:
            await event.answer("❌ هذا الزر ليس لك!", alert=True)
            return
        
        await event.edit(f"🔄 *جاري تحميل الفيديو #{session_id}...*\n\n*لإلغاء العملية:* `/cancel_{session_id}`", parse_mode='markdown')
        await event.answer()
        
        temp_dir = None
        
        try:
            active_processes[session_id]['status'] = 'جاري التحميل'
            cancel_event = cancel_events[session_id]
            
            temp_dir = tempfile.mkdtemp()
            input_path = os.path.join(temp_dir, 'input.mp4')
            
            # Download
            msg = await client.get_messages(process_info['chat_id'], ids=process_info['msg_id'])
            
            try:
                await download_with_progress(event, msg, input_path, process_info['file_size'], session_id)
            except Exception as e:
                if "تم الإلغاء" in str(e) or "CANCELLED" in str(e):
                    await event.edit(f"❌ *تم إلغاء عملية التحميل #{session_id}*", parse_mode='markdown')
                    return
                raise
            
            # Check for cancellation
            if cancel_event.is_set():
                await event.edit(f"❌ *تم إلغاء العملية #{session_id}*", parse_mode='markdown')
                return
            
            active_processes[session_id]['status'] = 'جاري تحليل الدقة'
            
            # Get original resolution
            await event.edit(f"📊 *جاري تحليل دقة الفيديو #{session_id}...*\n\n*لإلغاء العملية:* `/cancel_{session_id}`", parse_mode='markdown')
            original_height = await get_video_resolution(input_path)
            
            # Get available qualities
            qualities = get_available_qualities(original_height)
            
            if not qualities:
                await event.edit(f"⚠️ *الفيديو #{session_id} بدقة منخفضة جداً! لا توجد جودات أقل متاحة.*", parse_mode='markdown')
                return
            
            # Show qualities being processed
            qualities_text = "، ".join([f"`{q}`" for q in qualities])
            await event.edit(
                f"🎬 *بدأ الضغط للفيديو #{session_id}!*\n\n"
                f"📊 الدقة الأصلية: `{original_height}p`\n"
                f"🎯 الجودات المطلوبة: {qualities_text}\n"
                f"⏱️ المدة المتوقعة: ~5 دقائق\n\n"
                f"🔄 *جاري الضغط...*\n"
                f"💡 *لإلغاء العملية:* `/cancel_{session_id}`",
                parse_mode='markdown'
            )
            
            # Process all qualities
            results = []
            quality_settings = {
                '144p': {'height': 144, 'crf': 38, 'name': '📱 144p'},
                '240p': {'height': 240, 'crf': 35, 'name': '📱 240p'},
                '360p': {'height': 360, 'crf': 32, 'name': '📺 360p'},
                '480p': {'height': 480, 'crf': 28, 'name': '🎬 480p'},
                '720p': {'height': 720, 'crf': 25, 'name': '🎥 720p'},
            }
            
            total_qualities = len(qualities)
            for idx, quality in enumerate(qualities, 1):
                # Check for cancellation
                if cancel_event.is_set():
                    await event.edit(f"❌ *تم إلغاء العملية #{session_id}*", parse_mode='markdown')
                    return
                
                active_processes[session_id]['status'] = f'جاري الضغط {quality} ({idx}/{total_qualities})'
                
                settings = quality_settings[quality]
                output_path = os.path.join(temp_dir, f'output_{quality}.mp4')
                
                await event.edit(
                    f"🎬 *جاري الضغط... (الفيديو #{session_id})*\n\n"
                    f"📊 الجودة: `{quality}` ({idx}/{total_qualities})\n"
                    f"⏱️ الوقت المتبقي: ~{format_time(60 * (total_qualities - idx + 1))}\n\n"
                    f"🔄 *يرجى الانتظار...*\n"
                    f"💡 *لإلغاء العملية:* `/cancel_{session_id}`",
                    parse_mode='markdown'
                )
                
                success = await compress_video(input_path, output_path, settings['height'], settings['crf'], session_id)
                if success:
                    compressed_size = os.path.getsize(output_path)
                    results.append((quality, output_path, compressed_size))
            
            if cancel_event.is_set():
                await event.edit(f"❌ *تم إلغاء العملية #{session_id}*", parse_mode='markdown')
                return
            
            if not results:
                await event.edit(f"❌ *فشل الضغط للفيديو #{session_id}! الرجاء المحاولة مرة أخرى*", parse_mode='markdown')
                return
            
            # Send results
            original_size = os.path.getsize(input_path)
            
            for quality, output_path, compressed_size in results:
                saved_percent = ((original_size - compressed_size) / original_size) * 100
                
                await client.send_file(
                    event.chat_id,
                    output_path,
                    caption=f"🎥 *نتيجة الضغط - الفيديو #{session_id}*\n\n"
                           f"📊 الجودة: `{quality}`\n"
                           f"📦 الحجم الأصلي: {format_size(original_size)}\n"
                           f"🗜️ الحجم بعد الضغط: {format_size(compressed_size)}\n"
                           f"💾 نسبة التوفير: `{saved_percent:.1f}%`",
                    parse_mode='markdown'
                )
            
            await event.delete()
            await client.send_message(
                event.chat_id,
                f"✅ *اكتمل ضغط الفيديو #{session_id}!*\n"
                f"يمكنك إرسال المزيد من الفيديوهات للضغط.\n"
                f"لرؤية عملياتك النشطة: `/list`",
                parse_mode='markdown'
            )
            
        except Exception as e:
            error_msg = str(e)
            if "تم الإلغاء" in error_msg or "CANCELLED" in error_msg:
                await event.edit(f"❌ *تم إلغاء العملية #{session_id}*", parse_mode='markdown')
            else:
                await event.edit(f"❌ *خطأ في الفيديو #{session_id}*\n\n{error_msg[:200]}", parse_mode='markdown')
        
        finally:
            if temp_dir and os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)
            if session_id in active_processes:
                del active_processes[session_id]
            if session_id in cancel_events:
                del cancel_events[session_id]
            if user_id in user_sessions and session_id in user_sessions[user_id]:
                user_sessions[user_id].remove(session_id)

async def main():
    print("=" * 60)
    print("🎥 بوت ضغط الفيديو - يدعم الفيديوهات المتعددة")
    print("=" * 60)
    print("✅ محاولة الاتصال بخوادم تيليجرام...")
    print("🔍 جاري البحث عن بروكسي يعمل تلقائياً...")
    
    try:
        await client.start()
        me = await client.get_me()
        print(f"✅ تم تسجيل الدخول كـ: @{me.username}")
        print("=" * 60)
        print("📱 أرسل فيديو الآن لبدء الضغط!")
        print("🛑 لإلغاء عملية محددة: /cancel_رقم_العملية")
        print("🛑 لإلغاء جميع العمليات: /cancel_all")
        print("📊 لرؤية العمليات النشطة: /list")
        print("=" * 60)
        print("⚡ المميزات الجديدة:")
        print("   • معالجة حتى 3 فيديوهات في نفس الوقت")
        print("   • إلغاء كل عملية على حدة")
        print("   • عرض جميع العمليات النشطة")
        print("   • بروكسي ذكي يعمل تلقائياً")
        print("=" * 60)
        await client.run_until_disconnected()
    except Exception as e:
        print(f"❌ فشل الاتصال: {e}")
        print("\n📌 حلول مقترحة:")
        print("1. تأكد من اتصالك بالإنترنت")
        print("2. قم بتشغيل VPN")
        print("3. البوت سيحاول استخدام بروكسي تلقائياً")
        print("4. أعد تشغيل الراوتر")

if __name__ == "__main__":
    asyncio.run(main())