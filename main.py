import json
import telebot
import time
import mysql
import re
import random, string
import base64
import cv2
import requests
from io import BytesIO
from PIL import Image

import config

from mysql import connector
from telebot import types
from sql import *

from yoomoney import Quickpay
from yoomoney import Client

def randomword(length):
   letters = string.ascii_lowercase
   return ''.join(random.choice(letters) for i in range(length))

def crop_base64_image(base64_str, left, top, right, bottom, output_format='PNG'):
    """
    Обрезает изображение в формате Base64 по заданным координатам
    
    :param base64_str: строка Base64 с изображением
    :param left: координата X левого верхнего угла
    :param top: координата Y левого верхнего угла
    :param right: координата X правого нижнего угла
    :param bottom: координата Y правого нижнего угла
    :param output_format: формат выходного изображения (PNG, JPEG и т.д.)
    :return: строка Base64 обрезанного изображения
    """
    # Удаляем префикс data URL если он есть
    if base64_str.startswith('data:image'):
        base64_str = base64_str.split(',', 1)[1]
    
    # Декодируем Base64 в бинарные данные
    image_data = base64.b64decode(base64_str)
    
    # Создаем объект изображения из бинарных данных
    image = Image.open(BytesIO(image_data))
    
    # Обрезаем изображение
    cropped_image = image.crop((left, top, right, bottom))
    
    # Сохраняем обрезанное изображение в буфер
    buffered = BytesIO()
    cropped_image.save(buffered, format=output_format)
    
    # Кодируем обратно в Base64
    return base64.b64encode(buffered.getvalue()).decode('utf-8')

# Создаем экземпляр бота
bot = telebot.TeleBot(config.TELEGRAM_TOKEN)

# Функция, обрабатывающая команду /start
@bot.message_handler(commands=["start"])
def start(m, res=False):
    user_data = m.from_user
    user_id = user_data.id
    
    sql = "SELECT * FROM `users` WHERE `id`='" + str(user_id) + "'"
    result = sql_query(sql)
    
    if(len(result) == 0):
        chat_data = bot.get_chat(user_id)
        tg_username = (chat_data.username, "not_setted")[chat_data.username == None]

        referrer = 0

        if " " in m.text:
            referrer_candidate = m.text.split()[1]

            sql = "SELECT * FROM `users` WHERE `id`='" + str(referrer_candidate) + "'"
            result = sql_query(sql)

            if(len(result) != 0):
                referrer = referrer_candidate

        sql = "INSERT INTO `users`(`id`, `role`, `telegram_username`, `status`, `ref_id`) VALUES ('"+str(user_id)+"','user','" + tg_username + "','main_menu','" + str(referrer) + "')"
        sql_query(sql)

        sql = "INSERT INTO `user_balance`(`user_id`, `balance`, `refs`) VALUES ('"+str(user_id)+"','0','0')"
        sql_query(sql)

        sql = "INSERT INTO `subscription`(`user_id`, `purchase_date`, `end_date`, `type`) VALUES ('"+str(user_id)+"',NOW(),NOW() + INTERVAL 3 DAY,'demo')"
        sql_query(sql)

    keyboard = [
        [
            types.InlineKeyboardButton(text='Поиск 🔎', callback_data=json.dumps({"action":"search"})),
            types.InlineKeyboardButton(text='Баланс 💰', callback_data=json.dumps({"action":"balance"}))
        ],
        [
            types.InlineKeyboardButton(text='Партнерка 👥', callback_data=json.dumps({"action":"referals"})),
            types.InlineKeyboardButton(text='FAQ ❔', callback_data=json.dumps({"action":"help"}))
        ],
        [
            types.InlineKeyboardButton(text='Подписка 🗓', callback_data=json.dumps({"action":"subscribe"}))
        ]
    ]

    menu = types.InlineKeyboardMarkup(keyboard)

    bot.send_message(m.chat.id, 'FindYourBro - сервис поиска людей по фотографии.', reply_markup=menu)

# Получение сообщений от юзера
@bot.message_handler(content_types=["text"])
def handle_text(message):
    user_data = message.from_user
    user_id = user_data.id

    #обработка сообщений от пользователя

    sql = "UPDATE `users` SET `status`='main_menu' WHERE `id`='" + str(user_id) + "'"
    sql_query(sql)

    keyboard = [
        [
            types.InlineKeyboardButton(text='Поиск 🔎', callback_data=json.dumps({"action":"search"})),
            types.InlineKeyboardButton(text='Баланс 💰', callback_data=json.dumps({"action":"balance"}))
        ],
        [
            types.InlineKeyboardButton(text='Партнерка 👥', callback_data=json.dumps({"action":"referals"})),
            types.InlineKeyboardButton(text='FAQ ❔', callback_data=json.dumps({"action":"help"}))
        ],
        [
            types.InlineKeyboardButton(text='Подписка 🗓', callback_data=json.dumps({"action":"subscribe"}))
        ]
    ]

    menu = types.InlineKeyboardMarkup(keyboard)

    bot.send_message(message.chat.id, 'FindYourBro - сервис поиска людей по фотографии.', reply_markup=menu)

@bot.message_handler(content_types=['photo'])
def photo(message):
    user_data = message.from_user
    user_id = user_data.id

    sql = "SELECT * FROM `subscription` WHERE `user_id`='" + str(user_id) + "' AND `end_date`>NOW()"
    result = sql_query(sql)

    if(len(result) == 0):
        keyboard = [
            [
                types.InlineKeyboardButton(text='Подписка 🗓', callback_data=json.dumps({"action":"subscribe"}))
            ],
            [
                types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
            ]
        ]

        menu = types.InlineKeyboardMarkup(keyboard)

        bot.send_message(user_id, 'Для продолжения приобретите подписку', reply_markup=menu)
    else:
        sql = "SELECT * FROM `users` WHERE `id`='" + str(user_id) + "'"
        result = sql_query(sql)

        user_status = result[0][3]
        
        if(user_status != "await_photo"):
            sql = "UPDATE `users` SET `status`='main_menu' WHERE `id`='" + str(message.chat.id) + "'"
            sql_query(sql)

            keyboard = [
                [
                    types.InlineKeyboardButton(text='Поиск 🔎', callback_data=json.dumps({"action":"search"})),
                    types.InlineKeyboardButton(text='Баланс 💰', callback_data=json.dumps({"action":"balance"}))
                ],
                [
                    types.InlineKeyboardButton(text='Партнерка 👥', callback_data=json.dumps({"action":"referals"})),
                    types.InlineKeyboardButton(text='FAQ ❔', callback_data=json.dumps({"action":"help"}))
                ],
                [
                    types.InlineKeyboardButton(text='Подписка 🗓', callback_data=json.dumps({"action":"subscribe"}))
                ]
            ]

            menu = types.InlineKeyboardMarkup(keyboard)

            bot.send_message(message.chat.id, 'Для поиска людей нажмите на "Поиск 🔎".', reply_markup=menu)

            return

        fileID = message.photo[-1].file_id
        file_info = bot.get_file(fileID)
        
        downloaded_file = bot.download_file(file_info.file_path)

        with open("upload/temp.jpg", 'wb') as new_file:
            new_file.write(downloaded_file)

        with open("upload/temp.jpg", 'rb') as f:
            image_data = f.read()
            image_base64 = base64.b64encode(image_data).decode('utf-8')

        headers = {
            'Content-Type': 'application/json',
            "x-authorization-token": config.SEARCH4FACES_TOKEN
        }

        request_data = {
            'jsonrpc': "2.0",
            'method': "detectFaces",
            'id': "some_id",
            'params': {
                "image":image_base64
            }
        }
        
        response = requests.post(config.SEARCH4FACES_ADRESS, headers=headers, json=request_data)

        data = json.loads(response.text)

        if(len(data['result']['faces']) < 1):
            bot.send_message(message.chat.id, 'На фото не найдены лица!')

        if(len(data['result']['faces']) > 5):
            bot.send_message(message.chat.id, 'На фото слишком много лиц! Попробуйте обрезать фото.')

        sql = "UPDATE `users` SET `status`='main_menu' WHERE `id`='" + str(message.chat.id) + "'"
        sql_query(sql)
        
        s4f_image_identifier = data['result']['image']

        for face in data['result']['faces']:
            face_image = crop_base64_image(image_base64, int(face['x']) * data['result']['scale'], int(face['y']) * data['result']['scale'], (int(face['x']) * data['result']['scale']) + (int(face['width']) * data['result']['scale']), (int(face['y']) * data['result']['scale']) + (int(face['height']) * data['result']['scale']))

            try:
                # Декодируем base64 в бинарные данные
                image_data = base64.b64decode(face_image)
                # Отправляем изображение

                # print(json.dumps({"action":"search_face","face":face,"s4f_image_identifier":s4f_image_identifier,"source":"vk_wall"}))

                vk_wall_face_stored_data = json.dumps({"face":face,"s4f_image_identifier":s4f_image_identifier, "source":"vk_wall"})
                vk_ok_face_stored_data = json.dumps({"face":face,"s4f_image_identifier":s4f_image_identifier, "source":"vkok_avatar"})

                vk_wall_id = randomword(14)
                vk_ok_id = randomword(14)

                sql = "INSERT INTO `search_faces_data`(`id`, `data`) VALUES ('" + vk_wall_id + "','" + vk_wall_face_stored_data + "')"
                sql_query(sql)

                sql = "INSERT INTO `search_faces_data`(`id`, `data`) VALUES ('" + vk_ok_id + "','" + vk_ok_face_stored_data + "')"
                sql_query(sql)
                
                keyboard = [
                    [
                        types.InlineKeyboardButton(text='Фото профиля ВК', callback_data=json.dumps({"action":"search_face", "aditional":vk_wall_id}))
                    ],
                    [
                        types.InlineKeyboardButton(text='Аватарки ВК/ОК', callback_data=json.dumps({"action":"search_face", "aditional":vk_ok_id}))
                    ]
                ]

                menu = types.InlineKeyboardMarkup(keyboard)

                bot.send_photo(message.chat.id, image_data, reply_markup=menu)
            except Exception as e:
                bot.reply_to(message, f"Ошибка при отправке изображения: {e}")

@bot.callback_query_handler(func=lambda call: True)
def callback_inline(call):
    data = json.loads(call.data)

    if data['action'] == "subscribe":
        sql = "SELECT * FROM `subscription` WHERE `user_id`='" + str(call.message.chat.id) + "' AND `end_date`>NOW()"
        result = sql_query(sql)

        if(len(result) == 0):
            message_text = "У вас нет активной подписки!"
        
            keyboard = [
                [
                    types.InlineKeyboardButton(text='Выбрать тариф 🧩', callback_data=json.dumps({"action":"subscribe_selection"}))
                ],
                [
                    types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
                ]
            ]

        if(len(result) > 0):
            message_text = "Ваша подписка действует до " + str(result[0][3]) + "!"
        
            keyboard = [
                [
                    types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
                ]
            ]

        menu = types.InlineKeyboardMarkup(keyboard)

        bot.edit_message_text(message_text, call.message.chat.id, call.message.message_id, reply_markup=menu)

    if data['action'] == "subscribe_selection":
        sql = "SELECT * FROM `subscription` WHERE `user_id`='" + str(call.message.chat.id) + "' AND `end_date`>NOW()"
        result = sql_query(sql)

        if(len(result) > 0):
            message_text = "Ваша подписка действует до " + str(result[0][3]) + "!"
        
            keyboard = [
                [
                    types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
                ]
            ]

        if(len(result) == 0):
            message_text = "Выберите длительность подписки."
        
            keyboard = [
                [
                    types.InlineKeyboardButton(text='3 дня за 100р', callback_data=json.dumps({"action":"active_subscribe","type":"3day"}))
                ],
                [
                    types.InlineKeyboardButton(text='7 дней за 150р', callback_data=json.dumps({"action":"active_subscribe","type":"7day"}))
                ],
                [
                    types.InlineKeyboardButton(text='30 дней за 300р', callback_data=json.dumps({"action":"active_subscribe","type":"30day"}))
                ],
                [
                    types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
                ]
            ]

        menu = types.InlineKeyboardMarkup(keyboard)

        bot.edit_message_text(message_text, call.message.chat.id, call.message.message_id, reply_markup=menu)

    if data['action'] == "active_subscribe":
        subscription_type = data['type']

        sql = "SELECT * FROM `user_balance` WHERE `user_id`='" + str(call.message.chat.id) + "'"
        result = sql_query(sql)

        user_balance = result[0][1]

        subscribe_price = 0

        if subscription_type == "3day":
            subscribe_price = 100
            sql = "INSERT INTO `subscription`(`user_id`, `purchase_date`, `end_date`, `type`) VALUES ('"+str(call.message.chat.id)+"',NOW(),NOW() + INTERVAL 3 DAY,'3day')"
        
        if subscription_type == "7day":
            subscribe_price = 150
            sql = "INSERT INTO `subscription`(`user_id`, `purchase_date`, `end_date`, `type`) VALUES ('"+str(call.message.chat.id)+"',NOW(),NOW() + INTERVAL 7 DAY,'7day')"

        if subscription_type == "30day":
            subscribe_price = 300
            sql = "INSERT INTO `subscription`(`user_id`, `purchase_date`, `end_date`, `type`) VALUES ('"+str(call.message.chat.id)+"',NOW(),NOW() + INTERVAL 30 DAY,'30day')"

        if subscribe_price > user_balance:
            keyboard = [
                [
                    types.InlineKeyboardButton(text='Баланс 💰', callback_data=json.dumps({"action":"balance"}))
                ],
                [
                    types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
                ]
            ]

            menu = types.InlineKeyboardMarkup(keyboard)

            bot.edit_message_text('У вас недостаточно средств!', call.message.chat.id, call.message.message_id, reply_markup=menu)
        else:
            sql_query(sql)

            sql = "UPDATE `user_balance` SET `balance`=`balance`-" + str(subscribe_price) + " WHERE `user_id`='" + str(call.message.chat.id) + "'"
            sql_query(sql)

            keyboard = [
                [
                    types.InlineKeyboardButton(text='Поиск 🔎', callback_data=json.dumps({"action":"search"})),
                    types.InlineKeyboardButton(text='Баланс 💰', callback_data=json.dumps({"action":"balance"}))
                ],
                [
                    types.InlineKeyboardButton(text='Партнерка 👥', callback_data=json.dumps({"action":"referals"})),
                    types.InlineKeyboardButton(text='FAQ ❔', callback_data=json.dumps({"action":"help"}))
                ],
                [
                    types.InlineKeyboardButton(text='Подписка 🗓', callback_data=json.dumps({"action":"subscribe"}))
                ]
            ]

            menu = types.InlineKeyboardMarkup(keyboard)

            bot.edit_message_text('Подписка успешно активирована!', call.message.chat.id, call.message.message_id, reply_markup=menu)

    if data['action'] == "search_face":
        sql = "SELECT * FROM `subscription` WHERE `user_id`='" + str(call.message.chat.id) + "' AND `end_date`>NOW()"
        result = sql_query(sql)

        if(len(result) == 0):
            keyboard = [
                [
                    types.InlineKeyboardButton(text='Подписка 🗓', callback_data=json.dumps({"action":"subscribe"}))
                ],
                [
                    types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
                ]
            ]

            menu = types.InlineKeyboardMarkup(keyboard)

            bot.send_message(call.message.chat.id, 'Для продолжения приобретите подписку', reply_markup=menu)
        else:
            search_identifier = data['aditional']
            sql = "SELECT * FROM `search_faces_data` WHERE `id`='" + search_identifier + "'"
            result = sql_query(sql)

            search_data = json.loads(result[0][1])

            headers = {
                'Content-Type': 'application/json',
                "x-authorization-token": config.SEARCH4FACES_TOKEN
            }

            request_data = {
                'jsonrpc': "2.0",
                'method': "searchFace",
                'id': "some_id",
                'params': {
                    "image":search_data['s4f_image_identifier'],
                    "face":search_data['face'],
                    "source":search_data['source'],
                    "hidden":True,
                    "results":"5"
                }
            }
            
            response = requests.post(config.SEARCH4FACES_ADRESS, headers=headers, json=request_data)

            data = json.loads(response.text)

            if(len(data['result']['profiles']) == 0):
                sql = "UPDATE `users` SET `status`='main_menu' WHERE `id`='" + str(call.message.chat.id) + "'"
                sql_query(sql)

                keyboard = [
                    [
                        types.InlineKeyboardButton(text='Поиск 🔎', callback_data=json.dumps({"action":"search"})),
                        types.InlineKeyboardButton(text='Баланс 💰', callback_data=json.dumps({"action":"balance"}))
                    ],
                    [
                        types.InlineKeyboardButton(text='Партнерка 👥', callback_data=json.dumps({"action":"referals"})),
                        types.InlineKeyboardButton(text='FAQ ❔', callback_data=json.dumps({"action":"help"}))
                    ],
                    [
                        types.InlineKeyboardButton(text='Подписка 🗓', callback_data=json.dumps({"action":"subscribe"}))
                    ]
                ]

                menu = types.InlineKeyboardMarkup(keyboard)

                bot.send_message(call.message.chat.id, 'Совпадений не найдено!', reply_markup=menu)

            for profile in data['result']['profiles']:
                if len(profile['source']) != 0:
                    try:
                        bot.send_photo(call.message.chat.id, profile['source'])
                    except:
                        bot.send_message(call.message.chat.id, 'Оригинал фото недоступен!')
                else:
                    bot.send_message(call.message.chat.id, 'Оригинал фото недоступен!')

                if len(profile['photo']) != 0:
                    keyboard = [
                        [
                            types.InlineKeyboardButton(text='Перейти к фото', url=profile['photo'])
                        ],
                        [
                            types.InlineKeyboardButton(text='Перейти к профилю', url=profile['profile'])
                        ]
                    ]

                    menu = types.InlineKeyboardMarkup(keyboard)

                    bot.send_message(call.message.chat.id, 'Совпадение на ' + str(profile['score']) + '%.\n' + profile['first_name'] + ' ' + profile['last_name'], reply_markup=menu)
                else:
                    keyboard = [
                        [
                            types.InlineKeyboardButton(text='Перейти к профилю', url=profile['profile'])
                        ]
                    ]

                    menu = types.InlineKeyboardMarkup(keyboard)

                    bot.send_message(call.message.chat.id, 'Совпадение на ' + str(profile['score']) + '%.\n' + profile['first_name'] + ' ' + profile['last_name'], reply_markup=menu)

            sql = "UPDATE `users` SET `status`='main_menu' WHERE `id`='" + str(call.message.chat.id) + "'"
            sql_query(sql)

            keyboard = [
                [
                    types.InlineKeyboardButton(text='Поиск 🔎', callback_data=json.dumps({"action":"search"})),
                    types.InlineKeyboardButton(text='Баланс 💰', callback_data=json.dumps({"action":"balance"}))
                ],
                [
                    types.InlineKeyboardButton(text='Партнерка 👥', callback_data=json.dumps({"action":"referals"})),
                    types.InlineKeyboardButton(text='FAQ ❔', callback_data=json.dumps({"action":"help"}))
                ],
                [
                    types.InlineKeyboardButton(text='Подписка 🗓', callback_data=json.dumps({"action":"subscribe"}))
                ]
            ]

            menu = types.InlineKeyboardMarkup(keyboard)

            bot.send_message(call.message.chat.id, 'FindYourBro - сервис поиска людей по фотографии.', reply_markup=menu)

    if data['action'] == "search":
        sql = "SELECT * FROM `subscription` WHERE `user_id`='" + str(call.message.chat.id) + "' AND `end_date`>NOW()"
        result = sql_query(sql)

        if(len(result) == 0):
            keyboard = [
                [
                    types.InlineKeyboardButton(text='Подписка 🗓', callback_data=json.dumps({"action":"subscribe"}))
                ],
                [
                    types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
                ]
            ]

            menu = types.InlineKeyboardMarkup(keyboard)

            bot.edit_message_text('Для продолжения приобретите подписку', call.message.chat.id, call.message.message_id, reply_markup=menu)
        else:
            sql = "UPDATE `users` SET `status`='await_photo' WHERE `id`='"+str(call.message.chat.id)+"'"
            sql_query(sql)

            keyboard = [
                [
                    types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
                ]
            ]

            menu = types.InlineKeyboardMarkup(keyboard)

            bot.edit_message_text('Пришлите фото для поиска.', call.message.chat.id, call.message.message_id, reply_markup=menu)

    if data['action'] == "search_old":
        keyboard = [
            [
                types.InlineKeyboardButton(text='Фото профиля ВК', callback_data=json.dumps({"action":"use_source", "source":"vk_wall"}))
            ],
            [
                types.InlineKeyboardButton(text='Аватрки ВК и ОК(база 1)', callback_data=json.dumps({"action":"use_source", "source":"vkok_avatar"}))
            ],
            [
                types.InlineKeyboardButton(text='Аватрки ВК и ОК(база 2)', callback_data=json.dumps({"action":"use_source", "source":"vkokn_avatar"}))
            ],
            [
                types.InlineKeyboardButton(text='Фото профиля TikTok', callback_data=json.dumps({"action":"use_source", "source":"tt_avatar"}))
            ],
            [
                types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
            ]
        ]

        menu = types.InlineKeyboardMarkup(keyboard)

        bot.edit_message_text('Выберите базу для поиска.\n\nСтоимость поиска: 20 ₽', call.message.chat.id, call.message.message_id, reply_markup=menu)

    if data['action'] == "use_source":
        sql = "SELECT * FROM `user_balance` WHERE `user_id`='" + str(call.message.chat.id) + "'"
        user_balance_data = sql_query(sql)

        sql = "SELECT * FROM `config` WHERE `param`='search_price'"
        search_price_result =sql_query(sql)

        search_price = int(search_price_result[0][1])
        user_balance = int(user_balance_data[0][1])

        if user_balance<search_price:
            keyboard = [
                [
                    types.InlineKeyboardButton(text='К балансу 💶', callback_data=json.dumps({"action":"balance"}))
                ],
                [
                    types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
                ]
            ]

            menu = types.InlineKeyboardMarkup(keyboard)

            bot.edit_message_text('Недостаточно средств.', call.message.chat.id, call.message.message_id, reply_markup=menu, parse_mode='Markdown')

            return

        source = data['source']
        user_status = False

        match source:
            case "vk_wall":
                user_status = "await_photo_vk_wall"
            case "vkok_avatar":
                user_status = "await_photo_vkok_avatar"
            case "vkokn_avatar":
                user_status = "await_photo_vkokn_avatar"
            case "tt_avatar":
                user_status = "await_photo_tt_avatar"
        
        sql = "UPDATE `users` SET `status`='" + user_status + "' WHERE `id`='"+str(call.message.chat.id)+"'"
        sql_query(sql)

        keyboard = [
            [
                types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
            ]
        ]

        menu = types.InlineKeyboardMarkup(keyboard)

        bot.edit_message_text('Пришлите фото для поиска', call.message.chat.id, call.message.message_id, reply_markup=menu, parse_mode='Markdown')

    if data['action'] == "referals":
        keyboard = [
            [
                types.InlineKeyboardButton(text='Статистика 📊', callback_data=json.dumps({"action":"referals_stats"}))
            ],
            [
                types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
            ]
        ]

        menu = types.InlineKeyboardMarkup(keyboard)

        bot.edit_message_text('FindYourBro предлагает возможность заработать каждому. Приводи друзей по своей реферальной ссылке и получай 20% от пополнений всех приглашенных пользователей бессрочно.\n\n `'+ config.BOT_LNK +'?start=' + str(call.message.chat.id) + "`", call.message.chat.id, call.message.message_id, reply_markup=menu, parse_mode='Markdown')

    if data['action'] == "referals_stats":
        sql = "SELECT * FROM `users` WHERE `ref_id`='" + str(call.message.chat.id) + "'"
        user_refs = sql_query(sql)

        sql = "SELECT * FROM `balance_operations` WHERE `user_id`='"+str(call.message.chat.id)+"' AND `type`='ref_deduction'"
        full_ops_list = sql_query(sql)
        # все зачисления за рефералов

        sql = "SELECT * FROM `balance_operations` WHERE `user_id`='"+str(call.message.chat.id)+"' AND `type`='ref_deduction' AND `date` > NOW() - INTERVAL 30 DAY"
        last_ops_list = sql_query(sql)
        # зачисления за рефералов за последние 30 дней

        all_time_total = 0
        last_total = 0

        for operation in full_ops_list:
            all_time_total = all_time_total + operation[4]
        
        for operation in last_ops_list:
            last_total = last_total + operation[4]

        keyboard = [
            [
                types.InlineKeyboardButton(text='Назад 👥', callback_data=json.dumps({"action":"referals"}))
            ],
            [
                types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
            ]
        ]

        menu = types.InlineKeyboardMarkup(keyboard)

        bot.edit_message_text('Приведено рефералов: ' + str(len(user_refs)) + '.\n\nВсего получено за рефералов: ' + str(all_time_total) + ' ₽.\nЗа последние 30 дней: ' + str(last_total) + ' ₽.', call.message.chat.id, call.message.message_id, reply_markup=menu, parse_mode='Markdown')

    if data['action'] == "balance":
        sql = "SELECT * FROM `user_balance` WHERE `user_id`='"+str(call.message.chat.id)+"'"
        result = sql_query(sql)

        user_money = result[0][1]
        user_refs = result[0][2]

        keyboard = [
            [
                types.InlineKeyboardButton(text='Пополнить 🪪', callback_data=json.dumps({"action":"balance_top_up"})),
                types.InlineKeyboardButton(text='Вывести 💴', callback_data=json.dumps({"action":"referals_payout"}))
            ],
            [
                types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
            ]
        ]

        '''
            TODO вернуть кнопку после завершения основного функционала

            [
                types.InlineKeyboardButton(text='История операций 🗒', callback_data=json.dumps({"action":"balance_top_up"}))
            ]
        '''

        menu = types.InlineKeyboardMarkup(keyboard)

        bot.edit_message_text("Ваш баланс " + str(user_money) + " ₽.\nДля вывода за рефералов доступно " + str(user_refs) +" ₽.", call.message.chat.id, call.message.message_id, reply_markup=menu)

    if data['action'] == "balance_top_up":
        keyboard = [
            [
                types.InlineKeyboardButton(text='100 ₽', callback_data=json.dumps({"action":"payment", "amount":"100"})),
                types.InlineKeyboardButton(text='150 ₽', callback_data=json.dumps({"action":"payment", "amount":"150"})),
                types.InlineKeyboardButton(text='300 ₽', callback_data=json.dumps({"action":"payment", "amount":"300"})),
                types.InlineKeyboardButton(text='900 ₽', callback_data=json.dumps({"action":"payment", "amount":"900"}))
            ],
            [
                types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
            ]
        ]

        menu = types.InlineKeyboardMarkup(keyboard)

        bot.edit_message_text("Выберите сумму пополнения", call.message.chat.id, call.message.message_id, reply_markup=menu)

    if data['action'] == "payment":
        summ = data['amount']
        label = randomword(16)

        quickpay = Quickpay(
            receiver="4100116808859843",
            quickpay_form="shop",
            targets="Sponsor this project",
            paymentType="SB",
            sum=summ,
            label=label
        )

        sql = "INSERT INTO `transactions`(`label`, `user_id`, `summ`, `status`, `date`) VALUES ('" + str(label) + "','" + str(call.message.chat.id) + "','" + str(summ) + "','created',NOW())"
        sql_query(sql)

        url = quickpay.base_url

        data = {
            "action":"check_payment",
            "payment_label": label
        }

        markup = types.InlineKeyboardMarkup()

        btn = types.InlineKeyboardButton("Оплатить", url=url)
        btn_2 = types.InlineKeyboardButton("Проверить оплату", callback_data=json.dumps(data))
        markup.add(btn)
        markup.add(btn_2)

        bot.send_message(call.message.chat.id, "Оплатите счёт и проверьте поступление", reply_markup = markup)
        return

    if(data['action'] == "check_payment"):
        payment_label = data['payment_label']

        sql = "SELECT * FROM `transactions` WHERE `label`='" + str(payment_label) + "'"
        result = sql_query(sql)

        if(len(result)==0):
            bot.send_message(call.message.chat.id, "Транзакция не найдена!")
            return

        transaction = result[0]

        if(transaction[4] != "created"):
            bot.send_message(call.message.chat.id, "Транзакция уже завершена!")
            return

        client = Client(config.YOOMONAY_ACCESS_TOKEN)
        history = client.operation_history(label=payment_label)

        for operation in history.operations:
            if(operation.status == "success"):
                sql = "UPDATE `user_balance` SET `balance`=`balance`+" + str(transaction[3]) + " WHERE `user_id`='"+str(call.message.chat.id)+"'"
                sql_query(sql)

                sql = "INSERT INTO `balance_operations` (`user_id`, `balance`, `type`, `amount`, `date`) VALUES ('"+str(call.message.chat.id)+"', 'balance', 'top_up', '" + str(transaction[3]) + "', NOW())"
                sql_query(sql)

                sql = "UPDATE `transactions` SET `status`='success' WHERE `label`='" + str(payment_label) + "'"
                sql_query(sql)

                sql = "SELECT * FROM `users` WHERE `id`='" + str(call.message.chat.id) + "'"
                result = sql_query(sql)

                user_data = result[0]

                if(user_data[4] != 0):
                    # есть реферал
                    sql = "UPDATE `user_balance` SET `refs`=`refs`+"+ str(int(transaction[3]/100 * 20)) +" WHERE `user_id`='" + str(user_data[4]) + "'"
                    sql_query(sql)

                    sql = "INSERT INTO `balance_operations` (`user_id`, `balance`, `type`, `amount`, `date`) VALUES ('"+str(user_data[4])+"', 'refs', 'ref_deduction', '"+ str(int(transaction[3]/100 * 20)) + "', NOW())"
                    sql_query(sql)

                keyboard = [
                    [
                        types.InlineKeyboardButton(text='Поиск 🔎', callback_data=json.dumps({"action":"search"})),
                        types.InlineKeyboardButton(text='Баланс 💰', callback_data=json.dumps({"action":"balance"}))
                    ],
                    [
                        types.InlineKeyboardButton(text='Партнерка 👥', callback_data=json.dumps({"action":"referals"})),
                        types.InlineKeyboardButton(text='FAQ ❔', callback_data=json.dumps({"action":"help"}))
                    ],
                    [
                        types.InlineKeyboardButton(text='Подписка 🗓', callback_data=json.dumps({"action":"subscribe"}))
                    ]
                ]

                menu = types.InlineKeyboardMarkup(keyboard)

                bot.send_message(call.message.chat.id, "Транзакция завершена!\nСпасибо за покупку❤️", reply_markup=menu)
                return

        bot.send_message(call.message.chat.id, "Транзакция ожидает подтверждения!")
        return

    if data['action'] == "referals_payout":
        menu = types.InlineKeyboardMarkup()
        key1 = types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
        menu.add(key1)

        bot.edit_message_text('Раздел в разработке.', call.message.chat.id, call.message.message_id, reply_markup=menu)

    if data['action'] == "main_menu":
        sql = "UPDATE `users` SET `status`='main_menu' WHERE `id`='" + str(call.message.chat.id) + "'"
        sql_query(sql)

        keyboard = [
            [
                types.InlineKeyboardButton(text='Поиск 🔎', callback_data=json.dumps({"action":"search"})),
                types.InlineKeyboardButton(text='Баланс 💰', callback_data=json.dumps({"action":"balance"}))
            ],
            [
                types.InlineKeyboardButton(text='Партнерка 👥', callback_data=json.dumps({"action":"referals"})),
                types.InlineKeyboardButton(text='FAQ ❔', callback_data=json.dumps({"action":"help"}))
            ],
            [
                types.InlineKeyboardButton(text='Подписка 🗓', callback_data=json.dumps({"action":"subscribe"}))
            ]
        ]

        menu = types.InlineKeyboardMarkup(keyboard)

        bot.edit_message_text('FindYourBro - сервис поиска людей по фотографии.', call.message.chat.id, call.message.message_id, reply_markup=menu)

    if data['action'] == "help":
        menu = types.InlineKeyboardMarkup()
        key1 = types.InlineKeyboardButton(text='Меню 📄', callback_data=json.dumps({"action":"main_menu"}))
        menu.add(key1)

        first_paragraph = "1. Как мне найти человека по фото?\n\nДля этого выберите пункт 'поиск' в главном меню и пришлите фото, на котором не более 5 лиц. Бот пришлет выборку лиц, которые он нашел на фото. Под фото с нужным лицом выберите базу для поиска и получите результат. Обратите внимание, что для поиска у вас должна быть действующая подписка. При регистрации вы получаете 3 дня подписки бесплатно.\n\n"
        second_paragraph = "2. Как мне оплатить подписку?\n\nДля оплаты подписки перейдите в раздел 'подписка' в главном меню и выберите тариф. Обратите внимание, что на балансе должно быть достаточно средств. Узнать состояние счета и пополнить баланс можно в разделе 'баланс' в главном меню.\n\n"
        third_paragraph = "3. Как заработать на партнерке?\n\nПрисоединиться к партнерской программе достаточно просто. Вам нужно скопировать ссылку из раздела 'партнерка' в главном меню и поделиться ей. За каждое пополнение приведенного вами пользователя вы будете получать 20% от суммы пополнения.\n\n"
        four_paragraph = "4. Как вывести средства за рефералов?\n\nДля вывода средств за рефералов перейдите в раздел 'баланс' в главном меню. Перейдите в раздел 'вывести' и следуйте инструкциям."

        bot.edit_message_text(first_paragraph + second_paragraph + third_paragraph + four_paragraph, call.message.chat.id, call.message.message_id, reply_markup=menu)

while True:
    try:
        bot.polling(non_stop=True, interval=0)
    except Exception as e:
        print(e)
        time.sleep(5)
        continue