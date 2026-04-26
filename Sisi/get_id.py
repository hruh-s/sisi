# import telebot
#
# TOKEN = "8748478060:AAHJrK2QO1lHWiS627DjNYhK30vDKHPGrec"
# bot = telebot.TeleBot(TOKEN)
#
# @bot.message_handler(func=lambda m: True)
# def get_id(message):
#     print(message)
#     bot.send_message(message.chat.id, f"Твой chat_id: {message.chat.id}")
#
# bot.polling(none_stop=True)
