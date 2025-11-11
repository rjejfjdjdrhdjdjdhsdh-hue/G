import os
import numpy as np
from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup
import pyaudio
import wave
import threading
from collections import deque
import time
import asyncio
from datetime import datetime

# Telegram API credentials
api_id = 27494996  # Your API ID
api_hash = '791274de917e999ebab112e60f3a163e'  # Your API Hash
bot_token = '8451711340:AAHKG1GWBu6Pj1SeidPgAW2mQBxvwjLhEoE'  # Your Bot Token

# Your admin user ID
ADMIN_ID = 8268550086  # Replace with your actual Telegram ID

app = Client("voice_modifier_bot", api_id=api_id, api_hash=api_hash, bot_token=bot_token)

# Audio parameters
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100

class VoiceModifier:
    def __init__(self):
        self.audio = pyaudio.PyAudio()
        self.is_modifying = False
        self.is_forwarding = False
        self.modified_audio_buffer = deque(maxlen=100)
        self.effect_level = "extreme"
        self.target_chat_id = None  # Target VC chat ID
        
    def apply_dangerous_effect(self, audio_data):
        """Apply dangerous voice effects"""
        try:
            audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32)
            
            if self.effect_level == "light":
                # Light distortion + pitch down
                distorted = audio_array * 1.5
                distorted = np.clip(distorted, -32768, 32767)
                # Slow down slightly
                return distorted.astype(np.int16).tobytes()
                
            elif self.effect_level == "medium":
                # Heavy distortion + reverb effect
                distorted = audio_array * 2.5
                # Add clipping distortion
                distorted = np.tanh(distorted / 32768) * 32767
                # Pitch down
                distorted = self._change_pitch(distorted, 0.8)
                return distorted.astype(np.int16).tobytes()
                
            elif self.effect_level == "heavy":
                # Extreme distortion + demonic effect
                distorted = audio_array * 4.0
                # Hard clipping
                distorted = np.clip(distorted, -25000, 25000)
                # Add harmonics
                harmonics = distorted * 0.3 * np.sin(distorted / 1000)
                distorted = distorted + harmonics
                # Deep pitch
                distorted = self._change_pitch(distorted, 0.6)
                # Add reverb
                distorted = self._add_reverb(distorted)
                return distorted.astype(np.int16).tobytes()
                
            else:  # extreme
                # DEMONIC VOICE EFFECT
                distorted = audio_array * 6.0
                
                # Extreme clipping and saturation
                distorted = np.tanh(distorted / 16000) * 30000
                
                # Very deep pitch (demonic)
                distorted = self._change_pitch(distorted, 0.4)
                
                # Add multiple harmonics for robotic effect
                t = np.arange(len(distorted)) / RATE
                harmonic1 = distorted * 0.5 * np.sin(2 * np.pi * 50 * t)
                harmonic2 = distorted * 0.3 * np.sin(2 * np.pi * 100 * t)
                distorted = distorted + harmonic1 + harmonic2
                
                # Heavy reverb
                distorted = self._add_heavy_reverb(distorted)
                
                # Final compression
                distorted = np.clip(distorted, -32000, 32000)
                
                return distorted.astype(np.int16).tobytes()
                
        except Exception as e:
            print(f"Effect error: {e}")
            return audio_data
    
    def _change_pitch(self, audio_array, factor):
        """Change pitch of audio"""
        indices = np.round(np.arange(0, len(audio_array), factor))
        indices = indices[indices < len(audio_array)].astype(int)
        return audio_array[indices]
    
    def _add_reverb(self, audio_array):
        """Add reverb effect"""
        reverb = np.zeros_like(audio_array)
        delay_samples = int(0.1 * RATE)  # 100ms delay
        
        for i in range(len(audio_array)):
            if i >= delay_samples:
                reverb[i] = audio_array[i] + 0.3 * audio_array[i - delay_samples]
            else:
                reverb[i] = audio_array[i]
                
        return reverb
    
    def _add_heavy_reverb(self, audio_array):
        """Add heavy reverb for demonic effect"""
        reverb = audio_array.copy()
        delays = [int(0.1 * RATE), int(0.2 * RATE), int(0.3 * RATE)]
        factors = [0.5, 0.3, 0.2]
        
        for delay, factor in zip(delays, factors):
            for i in range(len(audio_array)):
                if i >= delay:
                    reverb[i] += factor * audio_array[i - delay]
                    
        return np.clip(reverb, -32768, 32767)
    
    def start_voice_modification(self, target_chat_id=None):
        """Start modifying and forwarding voice"""
        if self.is_modifying:
            return False
            
        self.target_chat_id = target_chat_id
        self.is_modifying = True
        self.modified_audio_buffer.clear()
        
        # Start modification thread
        self.modification_thread = threading.Thread(target=self._modification_loop)
        self.modification_thread.daemon = True
        self.modification_thread.start()
        
        return True
    
    def _modification_loop(self):
        """Main voice modification loop"""
        try:
            stream_in = self.audio.open(
                format=FORMAT,
                channels=CHANNELS,
                rate=RATE,
                input=True,
                frames_per_buffer=CHUNK
            )
            
            print("🎭 VOICE MODIFICATION ACTIVE!")
            print(f"💀 Effect Level: {self.effect_level.upper()}")
            print("🎤 Listening to your voice...")
            
            while self.is_modifying:
                try:
                    # Read input audio
                    input_data = stream_in.read(CHUNK, exception_on_overflow=False)
                    
                    # Apply dangerous effects
                    modified_data = self.apply_dangerous_effect(input_data)
                    
                    # Store in buffer for forwarding
                    self.modified_audio_buffer.append(modified_data)
                    
                    # If forwarding is enabled, send to target
                    if self.is_forwarding and self.target_chat_id:
                        asyncio.run_coroutine_threadsafe(
                            self._forward_audio(modified_data),
                            app.loop
                        )
                    
                except Exception as e:
                    print(f"Modification error: {e}")
                    break
                
                time.sleep(0.01)
                
        except Exception as e:
            print(f"Modification loop error: {e}")
        finally:
            try:
                stream_in.stop_stream()
                stream_in.close()
            except:
                pass
    
    async def _forward_audio(self, audio_data):
        """Forward modified audio to target chat"""
        try:
            # Save audio to temporary file
            filename = f"modified_{int(time.time())}.wav"
            self._save_audio_chunk(audio_data, filename)
            
            # Send as voice message
            await app.send_voice(
                chat_id=self.target_chat_id,
                voice=filename,
                caption="🔊 Modified Voice"
            )
            
            # Cleanup
            try:
                os.remove(filename)
            except:
                pass
                
        except Exception as e:
            print(f"Forwarding error: {e}")
    
    def _save_audio_chunk(self, audio_data, filename):
        """Save audio chunk to file"""
        try:
            wf = wave.open(filename, 'wb')
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(self.audio.get_sample_size(FORMAT))
            wf.setframerate(RATE)
            wf.writeframes(audio_data)
            wf.close()
        except Exception as e:
            print(f"Save error: {e}")
    
    def start_forwarding(self, target_chat_id):
        """Start forwarding to specific chat"""
        self.target_chat_id = target_chat_id
        self.is_forwarding = True
        return f"🎯 Forwarding to Chat ID: {target_chat_id}"
    
    def stop_forwarding(self):
        """Stop forwarding"""
        self.is_forwarding = False
        return "🛑 Forwarding stopped"
    
    def set_effect_level(self, level):
        """Set effect intensity level"""
        valid_levels = ["light", "medium", "heavy", "extreme"]
        if level in valid_levels:
            self.effect_level = level
            return f"💀 Effect level set to: {level.upper()}"
        else:
            return "❌ Invalid effect level"
    
    def stop_modification(self):
        """Stop all voice modification"""
        self.is_modifying = False
        self.is_forwarding = False
        self.target_chat_id = None
        
        if hasattr(self, 'modification_thread'):
            self.modification_thread.join(timeout=2)
    
    def get_status(self):
        """Get current status"""
        return {
            'modifying': self.is_modifying,
            'forwarding': self.is_forwarding,
            'effect_level': self.effect_level,
            'target_chat': self.target_chat_id,
            'buffer_size': len(self.modified_audio_buffer)
        }

# Initialize voice modifier
modifier = VoiceModifier()

def admin_only(func):
    """Decorator to restrict commands to admin only"""
    async def wrapper(client, message):
        if message.from_user.id != ADMIN_ID:
            await message.reply_text("❌ **Access Denied!** Only admin can use this command.")
            return
        return await func(client, message)
    return wrapper

@app.on_message(filters.command("start"))
async def start_command(client, message: Message):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🎭 Start Voice Mod", callback_data="start_mod")],
        [InlineKeyboardButton("🛑 Stop Mod", callback_data="stop_mod")],
        [InlineKeyboardButton("🎯 Set Target VC", callback_data="set_target")],
        [InlineKeyboardButton("💀 Effect Level", callback_data="effect_level")],
        [InlineKeyboardButton("📊 Status", callback_data="status")],
        [InlineKeyboardButton("🚀 Start Forwarding", callback_data="start_forward")]
    ])
    
    await message.reply_text(
        "🎭 **DANGEROUS VOICE MODIFIER**\n\n"
        "**Features:**\n"
        "• Real-time voice modification\n"
        "• Demonic/Robotic voice effects\n"
        "• Forward to other Telegram VCs\n"
        "• Multiple effect levels\n\n"
        "**Current Effect:** EXTREME DEMONIC\n"
        "**Your voice will sound KILLER!** 💀",
        reply_markup=keyboard
    )

@app.on_message(filters.command("modify"))
@admin_only
async def modify_command(client, message: Message):
    if modifier.start_voice_modification():
        await message.reply_text(
            "🎭 **VOICE MODIFICATION STARTED!**\n\n"
            "💀 **Effect:** EXTREME DEMONIC\n"
            "🎤 **Now listening to your microphone...**\n"
            "🔊 Speak anything - it will sound DANGEROUS!\n\n"
            "Use /forward to send to another VC"
        )
    else:
        await message.reply_text("❌ Modification already running!")

@app.on_message(filters.command("forward"))
@admin_only
async def forward_command(client, message: Message):
    try:
        target_id = int(message.text.split()[1])
        result = modifier.start_forwarding(target_id)
        await message.reply_text(
            f"🎯 **FORWARDING ACTIVATED!**\n\n"
            f"{result}\n"
            f"💀 Your modified voice will be sent there\n"
            f"🔊 Every sound you make will be forwarded!"
        )
    except:
        await message.reply_text(
            "Usage: /forward <chat_id>\n\n"
            "Get Chat ID: /getid command use karein"
        )

@app.on_message(filters.command("getid"))
async def get_id_command(client, message: Message):
    chat_id = message.chat.id
    await message.reply_text(f"📋 **Chat ID:** `{chat_id}`")

@app.on_message(filters.command("effect"))
@admin_only
async def effect_command(client, message: Message):
    try:
        level = message.text.split()[1].lower()
        result = modifier.set_effect_level(level)
        
        effect_descriptions = {
            "light": "Mild distortion + slight pitch change",
            "medium": "Heavy distortion + reverb", 
            "heavy": "Extreme distortion + demonic pitch",
            "extreme": "ULTIMATE DEMONIC VOICE + robotic effects"
        }
        
        await message.reply_text(
            f"💀 **VOICE EFFECT UPDATED**\n\n"
            f"{result}\n"
            f"📝 {effect_descriptions.get(level, 'Unknown effect')}\n\n"
            f"*Speak to test the new effect!*"
        )
    except:
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔈 LIGHT", callback_data="effect_light"),
             InlineKeyboardButton("🔊 MEDIUM", callback_data="effect_medium")],
            [InlineKeyboardButton("🔉 HEAVY", callback_data="effect_heavy"),
             InlineKeyboardButton("💀 EXTREME", callback_data="effect_extreme")]
        ])
        await message.reply_text(
            "💀 **SELECT VOICE EFFECT LEVEL**\n\n"
            "**🔈 LIGHT** - Mild distortion\n"
            "**🔊 MEDIUM** - Heavy distortion + reverb\n"
            "**🔉 HEAVY** - Extreme distortion + demonic\n"
            "**💀 EXTREME** - ULTIMATE DEMONIC + robotic\n\n"
            "Current: EXTREME",
            reply_markup=keyboard
        )

@app.on_message(filters.command("stop"))
@admin_only
async def stop_command(client, message: Message):
    modifier.stop_modification()
    await message.reply_text(
        "🛑 **ALL MODIFICATION STOPPED!**\n\n"
        "• Voice modification stopped\n"
        "• Forwarding stopped\n"
        "• Microphone released"
    )

@app.on_message(filters.command("status"))
@admin_only
async def status_command(client, message: Message):
    status = modifier.get_status()
    
    response = "🎭 **VOICE MODIFIER STATUS**\n\n"
    response += f"🔊 Modification: {'✅ **ACTIVE**' if status['modifying'] else '❌ INACTIVE'}\n"
    response += f"🎯 Forwarding: {'✅ **ACTIVE**' if status['forwarding'] else '❌ INACTIVE'}\n"
    response += f"💀 Effect Level: **{status['effect_level'].upper()}**\n"
    response += f"📡 Target Chat: `{status['target_chat']}`\n"
    response += f"📊 Buffer: {status['buffer_size']} chunks\n\n"
    
    if status['modifying']:
        response += "🎤 **Speak into your microphone!**\n"
        response += "🔊 **Your voice is being modified in real-time!**\n"
    
    await message.reply_text(response)

@app.on_callback_query()
async def handle_callbacks(client, callback_query):
    user_id = callback_query.from_user.id
    
    if user_id != ADMIN_ID:
        await callback_query.answer("❌ Access Denied!", show_alert=True)
        return
    
    data = callback_query.data
    
    if data == "start_mod":
        if modifier.start_voice_modification():
            await callback_query.message.edit_text(
                "🎭 **VOICE MODIFICATION ACTIVE!**\n\n"
                "💀 **EXTREME DEMONIC EFFECT ENABLED**\n"
                "🎤 **Microphone is LIVE**\n"
                "🔊 **Speak anything - it will sound DANGEROUS!**\n\n"
                "*Test by speaking into your microphone...*"
            )
        else:
            await callback_query.answer("⚠️ Already running!", show_alert=True)
    
    elif data == "stop_mod":
        modifier.stop_modification()
        await callback_query.message.edit_text(
            "🛑 **MODIFICATION STOPPED**\n\n"
            "All voice processing stopped.\n"
            "Microphone released."
        )
    
    elif data == "start_forward":
        await callback_query.message.edit_text(
            "🎯 **SET FORWARDING TARGET**\n\n"
            "Use command: `/forward <chat_id>`\n\n"
            "To get Chat ID:\n"
            "1. Target group/VC mein jayein\n"
            "2. `/getid` command bhejein\n"
            "3. ID copy karein\n"
            "4. `/forward ID` use karein\n\n"
            "Example: `/forward -1001234567890`"
        )
    
    elif data == "set_target":
        await callback_query.message.edit_text(
            "📋 **GET TARGET CHAT ID**\n\n"
            "1. Target VC/group mein jayein\n"
            "2. Message bhejein: `/getid`\n"
            "3. ID copy karein (e.g., -1001234567890)\n"
            "4. Use command: `/forward <ID>`\n\n"
            "Example: `/forward -1001234567890`"
        )
    
    elif data == "effect_level":
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔈 LIGHT", callback_data="effect_light"),
             InlineKeyboardButton("🔊 MEDIUM", callback_data="effect_medium")],
            [InlineKeyboardButton("🔉 HEAVY", callback_data="effect_heavy"),
             InlineKeyboardButton("💀 EXTREME", callback_data="effect_extreme")],
            [InlineKeyboardButton("🔙 Back", callback_data="back_main")]
        ])
        await callback_query.message.edit_text(
            "💀 **SELECT VOICE EFFECT**\n\n"
            "**🔈 LIGHT** - Basic distortion\n"
            "**🔊 MEDIUM** - Heavy + reverb\n"
            "**🔉 HEAVY** - Demonic voice\n"
            "**💀 EXTREME** - ULTIMATE KILLER EFFECT\n\n"
            "Current: **EXTREME**",
            reply_markup=keyboard
        )
    
    elif data.startswith("effect_"):
        level = data.split("_")[1]
        result = modifier.set_effect_level(level)
        
        level_names = {
            "light": "LIGHT DISTORTION",
            "medium": "HEAVY DISTORTION + REVERB", 
            "heavy": "DEMONIC VOICE",
            "extreme": "ULTIMATE KILLER EFFECT"
        }
        
        await callback_query.message.edit_text(
            f"💀 **EFFECT UPDATED!**\n\n"
            f"**{level_names[level]}**\n"
            f"🎤 Speak to test new effect!\n\n"
            f"*Your voice will sound: {level.upper()}*"
        )
    
    elif data == "status":
        status = modifier.get_status()
        status_text = "🎭 **CURRENT STATUS**\n\n"
        status_text += f"Modification: {'✅ ON' if status['modifying'] else '❌ OFF'}\n"
        status_text += f"Forwarding: {'✅ ON' if status['forwarding'] else '❌ OFF'}\n"
        status_text += f"Effect: {status['effect_level'].upper()}\n"
        status_text += f"Target: {status['target_chat'] or 'Not set'}"
        
        await callback_query.message.edit_text(status_text)
    
    elif data == "back_main":
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎭 Start Voice Mod", callback_data="start_mod")],
            [InlineKeyboardButton("🛑 Stop Mod", callback_data="stop_mod")],
            [InlineKeyboardButton("🎯 Set Target VC", callback_data="set_target")],
            [InlineKeyboardButton("💀 Effect Level", callback_data="effect_level")],
            [InlineKeyboardButton("📊 Status", callback_data="status")],
            [InlineKeyboardButton("🚀 Start Forwarding", callback_data="start_forward")]
        ])
        await callback_query.message.edit_text(
            "🎭 **DANGEROUS VOICE MODIFIER**\n\n"
            "**Ready to make your voice KILLER!** 💀\n\n"
            "**Current Effect:** EXTREME DEMONIC\n"
            "**Status:** Ready to modify\n\n"
            "Use buttons to control:",
            reply_markup=keyboard
        )
    
    await callback_query.answer()

@app.on_disconnect()
async def on_disconnect():
    modifier.stop_modification()

if __name__ == "__main__":
    print("🎭 DANGEROUS VOICE MODIFIER STARTING...")
    print("💀 Effect: EXTREME DEMONIC")
    print("🎤 Real-time voice modification ready!")
    print(f"👑 Admin ID: {ADMIN_ID}")
    app.run()