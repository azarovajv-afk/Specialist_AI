# Импорт необходимых модулей
import telebot # Основной модуль для работы с Telegram API
from telebot import types # Модуль для создания клавиатур и других типов данных
from request import gpt_request # Пользовательский модуль для запросов к GPT
from config import * # Импорт всех переменных из config.py (например, main_menu, question_menu, lessons)
import pickle # Модуль для сериализации/десериализации данных
import os # Модуль для работы с файловой системой
from mathgenerator import mathgen # Генератор математических задач
import random # Модуль для работы со случайными числами
from learn import init_learning_module, start_learning_session,learning_sessions, send_question_gpt

# Функция загрузки данных пользователей из файла
def load_user_data(): 
    # Проверка существования файла с данными
    if os.path.exists('user_data.pkl'):
        # Открытие файла в бинарном режиме для чтения
        with open('user_data.pkl','rb') as f:
            return pickle.load(f) # Десериализация данных
    return{} # Возврат пустого словаря, если файла нет

# Функция сохранения данных пользователей в файл 
def save_user_data(data): #выгрузка данных в файл
    with open('user_data.pkl','wb') as f: # Открытие файла в бинарном режиме для записи
        pickle.dump(data, f) # Сериализация данных

# Проверка регистрации пользователя по ID       
def is_user_registered(user_id): #проверка, что пользователь зарегестрирован
    user_data = load_user_data() # Загрузка данных всех пользователей
    # Проверка наличия user_id в ключах словаря (приведенных к строкам)
    if str(user_id) in list(user_data.keys()):
        return True
    else:
        return False
# Обработчик запросов к GPT
def giga(message):
    # Отправка ответа от GPT в чат
    bot.send_message(message.chat.id,gpt_request(message.text))
    return

# Глобальные переменные (создаются здесь впервые)
bot = telebot.TeleBot(open('api.txt').read()) # Инициализация бота с токеном из файла
init_learning_module(bot)
user_progres = {} # Словарь для отслеживания прогресса пользователей
math_levels = [[1,2],[3,4],[5,6]] # Уровни сложности математических задач
questions = [] # Список для хранения вопросов теста
admin_id = ['1258059728'] # Список ID администраторов (через запятую можно перечислить несколько намеров ID)

# Показать главное меню
def show_menu(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True) # Создание клавиатуры
    markup.add(*main_menu.values()) # Добавление кнопок из конфига
    bot.send_message(message.from_user.id, "Выберите действие:", 
                     reply_markup=markup)

# Показать меню вопросов (FAQ)
def show_questions(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True) 
    markup.add(*question_menu.values()) # Кнопки из конфига
    bot.send_message(message.from_user.id, "Выберите действие:", 
                     reply_markup=markup)

# Запуск математической игры
def math_game(message):
    # Обработка возврата в меню
    if message.text == 'Меню':
       show_menu(message)
       return 
    user_id = str(message.from_user.id)
    # Глобальная переменная для отслеживания прогресса
    global user_progres
    # Инициализация прогресса: [номер_задачи, правильные_ответы, id_сообщения]
    user_progres[user_id] = [0,0,'']
    markup_line = types.InlineKeyboardMarkup() # Инлайн-клавиатура
    level_math = load_user_data()[user_id]['level_math'] # Текущий уровень математики
    # Генерация случайной задачи из текущего уровня
    problem, answer = mathgen.genById(math_levels[level_math][random.randint(0,len(math_levels[level_math])-1)])
     # Очистка форматирования задачи
    problem = problem.replace(r'\cdot','*').replace(r'$','').replace(r'\div','/')
    answer = answer.replace(r'$','') # Очистка ответа
    corr = random.randint(0,3) # Случайная позиция правильного ответа
    # Создание 4 вариантов ответа
    for i in range(4):
         # Генерация ложного ответа
        _, fake = mathgen.genById(math_levels[level_math][random.randint(0,len(math_levels[level_math])-1)])
        fake = fake.replace(r'$','')
        # Создание кнопки с ответом (правильным или ложным)
        btn = types.InlineKeyboardButton(
            text = f'{answer if i==corr else fake}', # если i и corr равны, пишется answer, иначе fake
            callback_data=f'math_{i}_{corr}_{problem}' # Данные для обработки
        )
        markup_line.add(btn) # Добавление кнопки
    # Отправка задачи с кнопками    
    msg = bot.send_message(user_id, f'Решите пример:{problem}', reply_markup=markup_line)
    user_progres[user_id][2] = msg.message_id # Сохранение ID сообщения

# Выбор урока для изучения
def lesson_selection(message):
    if message.text == 'Меню': #если пользователь нажал меню - возвращаемся
        show_menu(message)
        return
    lesson = message.text #считываем урок, который пользователь выбрал
    lesson_folder = lessons[lesson] #считываем путь к конкретной папке урока из конфига
    try:
        # Отправка материалов урока
        send_materials(message,lesson_folder) #функция отправки файлов пользователю
        bot.send_message(message.chat.id, f'Файлы урока {lesson} успешно отправлены')
    except BaseException:
        bot.send_message(message.chat.id, 'Ошибка при отправке файлов')
    show_menu(message) # Возврат в меню

# Отправка учебных материалов
def send_materials(message, folder_path):
    # Перебор всех файлов в папке урока
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        # Обработка текстовых файлов
        if filename.endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8') as file:
                bot.send_message(message.from_user.id, f"Текст урока {file.read()}")
        # Обработка изображений        
        elif filename.endswith(('.jpg','.jpeg','.png')):
            with open(file_path, 'rb') as photo:
                bot.send_photo(message.from_user.id,photo)
        # Обработка видео
        elif filename.endswith(('.mp4','.mov')):
            with open(file_path, 'rb') as video:
                bot.send_video(message.from_user.id,video)
        # Обработка PDF
        elif filename.endswith('.pdf'):
            with open(file_path, 'rb') as pdf:
                bot.send_document(message.from_user.id,pdf, caption='Учебный файл')
        # Обработка аудио
        elif filename.endswith('.mp3'):
            with open(file_path, 'rb') as audio:
                bot.send_document(message.from_user.id,audio, caption='Аудио файл')

# Запуск тестирования
def test_mode(message):
    if message.text == 'Меню':
        show_menu(message)
        return
    # Использование глобальных переменных
    global questions, user_progres
    user_id = str(message.from_user.id)
     # Инициализация прогресса: [номер_вопроса, правильные_ответы, id_сообщения]
    user_progres[user_id] = [0,0,'']
    markup = types.ReplyKeyboardMarkup()
    markup.add('Меню') # Кнопка возврата
    lesson_name = list(lessons.keys())[int(message.text)-1] # Название урока
    bot.send_message(user_id, f"Начинает тест по уроку {lesson_name}",reply_markup=markup)
    try:
        # Чтение вопросов из файла
        questions = open('test_'+str(message.text)+'.txt','r',encoding='utf-8').readlines()
    except BaseException:
        bot.send_message(user_id,'Ошибка чтения файла')
        show_menu(message)
        return
    # Отправка первого вопроса
    send_question(message, questions[user_progres[user_id][0]])

# Отправка вопроса теста
def send_question(message, question):
    markup = types.InlineKeyboardMarkup() # Инлайн-клавиатура
    parts = question.split('_') # Разбивка строки вопроса
    user_id = str(message.from_user.id)
    # Формат вопроса: "Вопрос?_вариант1_вариант2_..._индекс_правильного_ответа"
    # Создание кнопок для каждого варианта
    for i, answer in enumerate(parts[1:-1]):
        btn = types.InlineKeyboardButton(
            text = answer,
            # Формат callback: "answer_номер_вопроса_индекс_ответа_правильный_ответ"
            callback_data=f'answer_{user_progres[user_id][0]}_{i}_{parts[-1]}'
        )
        markup.add(btn) # Добавление кнопки
    # Отправка вопроса с кнопками
    msg = bot.send_message(user_id, f'{user_progres[user_id][0]+1}. Вопрос {parts[0]}',reply_markup=markup)
    user_progres[user_id][2] = msg.message_id # Сохранение ID сообщения

# Обработчик ответов на вопросы теста
@bot.callback_query_handler(func=lambda call: call.data.startswith("answer_"))
def handle_answer(message):
    # Разбор данных callback: answer_номер_вопроса_выбранный_ответ_правильный_ответ
    _,ques,answ,corr = message.data.split('_')
    user_id = str(message.from_user.id)
    # Редактирование сообщения с вопросом (убираем кнопки)
    bot.edit_message_text(
        chat_id=user_id,
        message_id=user_progres[user_id][2],
        text=f'{ques} \nНомер ответа - {int(answ)+1}',
        reply_markup=None
    )
    # Увеличение счетчика вопросов
    user_progres[user_id][0]+=1
    # Проверка правильности ответа
    if int(answ) == int(corr):
        user_progres[user_id][1]+=1 # Увеличение счетчика правильных ответов
    # Проверка окончания теста
    if user_progres[user_id][0] != len(questions):
        bot.send_message(user_id, 'Следующий вопрос')
        send_question(message, questions[user_progres[user_id][0]])
    # Следующий вопрос
    else:
        bot.send_message(user_id, 'Тест завершён!')
        bot.send_message(user_id, f'Ты правильно ответил на {user_progres[user_id][1]}'
                         f' из {len(questions)} вопросов')
        user_data = load_user_data()
        # Расчет результата в процентах
        score = round(user_progres[user_id][1]*100/len(questions),2)
        # Проверка прохождения теста
        if score >= 60:
            user_data[user_id]['level']+=1 # Повышение уровня
            bot.send_message(user_id, 'Вы прошли тест по этому модулю')
        else:
            bot.send_message(user_id, 'Вы не прошли тест, попробуйте снова')
        save_user_data(user_data) # Сохранение данных
        show_menu(message) # Возврат в меню
        
# Обработчик ответов на математическую игру
@bot.callback_query_handler(func=lambda call: call.data.startswith('math'))
# срабатывает когда пользователь отправляет ответ на мат. пример
def math_answer(message):
    # Разбор данных: math_выбранный_ответ_правильный_ответ_текст_задачи
    _,answ,corr,problem = message.data.split('_')
    user_id = str(message.from_user.id)
    # Редактирование сообщения с задачей
    bot.edit_message_text(
        chat_id=user_id,
        message_id=user_progres[user_id][2],
        text=f'Пример {problem}, ваш ответ №{answ}',
        reply_markup=None
    )
    user_data = load_user_data()
    user_id = str(message.from_user.id)
    # Проверка правильности ответа
    if corr==answ:
        user_data[user_id]['score_math']+=1 # Увеличение счета
        # Проверка повышения уровня
        if user_data[user_id]['score_math']>=5:
            if user_data[user_id]['level_math']<2:
                user_data[user_id]['level_math']+=1 # Повышение уровня
            user_data[user_id]['score_math']=0 # Сброс счета
        save_user_data(user_data)
        bot.send_message(user_id,'Правильно!')
    else:
        bot.send_message(user_id,'Не правильно!')
    # Предложение продолжить
    msg = bot.send_message(user_id,f'Начать снова? Ваши очки - {user_data[user_id]['score_math']}'
                           f', ваш уровень - {user_data[user_id]['level_math']}')
    bot.register_next_step_handler(msg, math_game) # Обработчик для новой игры

# Обработчик команды /start
@bot.message_handler(commands=['start'])
def send_welcome(message): 
    bot.reply_to(message, "Привет! Я учебный бот.") # тело программы
    # Проверка регистрации пользователя
    if is_user_registered(message.from_user.id):
        bot.send_message(message.chat.id, 'Зарегистрирован')
        # Проверка администратора
        if str(message.from_user.id) in admin_id:
            markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
            markup.add(*admin_menu.values()) # Меню администратора
            bot.send_message(message.chat.id, "Вы администратор, выберите действие", 
                     reply_markup=markup)
        else:
            show_menu(message) # Обычное меню
    else:
        bot.send_message(message.chat.id, 'Не зарегистрирован')
        Register_menu(message) # Меню регистрации
    
# Меню регистрации
@bot.message_handler(commands=['register'])
def Register_menu(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    # Кнопка для отправки номера телефона
    btn_phone = types.KeyboardButton('Отправить номер телефона', request_contact=True)
    markup.add(btn_phone)
    bot.send_message(message.chat.id, 'Просьба пройти регистрацию.\n\n'
                     '1. Нажмите на кнопку, чтобы отправить номер телефона\n'
                     '2. Затем введите ФИО', reply_markup=markup)

# Обработчик получения контакта   
@bot.message_handler(content_types=['contact'])
def handle_contact(message):
   user_id = str(message.from_user.id) #получение ID пользователя
   phone = message.contact.phone_number #получаем номер телефона из сообщения, которое отправили
   user_data = load_user_data() #загружаем информацию о пользователях, которая уже есть
   # Создание записи для нового пользователя
   if user_id not in user_data: # проверяем, что пользователя с таким ID нет
       user_data[user_id] = {} #если его нет, то добавляем в список пользователей
   user_data[user_id]['phone'] = phone # Сохранение номера
   user_data[user_id]['level_math'] = 0  # Уровень в математике
   user_data[user_id]['score_math'] = 0  # Счет в математике
   user_data[user_id]['level'] = 0 # Инициализация общего уровня
   save_user_data(user_data) #сохраняем в файл полученную информацию
   bot.send_message(message.chat.id, 'Вы зарегистрированы')
   show_menu(message) # Переход в главное меню

  # msg = bot.send_message(message.chat.id,"Теперь введите ваши ФИО:")
  # bot.register_next_step_handler(msg, process_name_step)

# Основной обработчик текстовых сообщений
@bot.message_handler(func=lambda message: True) # блок обработки текстовых сообщений. Показывает как бот должен реагировать 
                # на обычные текстовые сообщения
def handle_buttons(message):
    # Обработка кнопки "Расписание"
    if message.text =='Расписание':
        # Отправка фото расписания из файла
        ph = open('расписание.webp','rb') # путь к фото, тип чтения. rb - читать не текстовый файл
        bot.send_photo(message.chat.id,ph,'Расписание')
        # Отправка фото расписания по URL
        url = 'https://стаорс.рф/image/cache/catalog/RHZ-raspisanie%20zvonkov/raspisanie_s_8-30-800x800.jpg'
        bot.send_photo(message.chat.id,url,'Расписание')
        # bot.reply_to(message,"Сейчас лето, занятий нет.")
        # inline_markup = types.InlineKeyboardMarkup() # создание "шаблона" для инлайн кнопки
        # btn = types.InlineKeyboardButton( # текст и ссылка для кнопки и ее инициализация
        #     text="Летние активности",
        #     url="https://leto.mos.ru/"
        # )
        # inline_markup.add(btn) # добавление кнопки в "шаблон" для инлайн кнопок
        # bot.send_message(message.chat.id, "Лучше посмотри летние активности",
        #                  reply_markup=inline_markup) # Отправка сообщения пользователю с кнопкой

    # Обработка кнопки "ДЗ"
    elif message.text == 'ДЗ':
        doc = open('Домашнее задание.pdf','rb') # открыли файл, который должен быть отправлен пользователю
        bot. send_document(message.chat.id, doc,caption='ДЗ',
                           visible_file_name='Файл ДЗ.pdf') # отправляя файл пользователю, мы его переназвали
        
       # bot.reply_to(message,"У вас каникулы!")
    # Обработка кнопки "Информация о школе"
    elif message.text == 'Информация о школе':
        school_site = "https://sch1194zg.mskobr.ru/"
        inline_markup = types.InlineKeyboardMarkup()
        inline_markup.add(types.InlineKeyboardButton("Перейти на сайт школы", url=school_site))
        bot.send_message(message.chat.id, "Официальный сайт школы:", reply_markup=inline_markup)
    # Обработка кнопки "Успеваемость"
    elif message.text == "Успеваемость":
        bot.send_message(message.chat.id, "Ты молодец!")
    # Обработка приветствия
    elif str(message.text).lower() == 'привет':
        bot.reply_to(message,"Привет! Чем Вам помочь?")
    # Обработка кнопки "Фото"
    elif message.text =='Фото':
        try:
            ph = open('name_file.jpg','rb') # путь к фото, тип чтения. rb - читать не текстовый файл
            bot.send_photo(message.chat.id,ph,'Ваше последнее фото')
        except BaseException:
            bot.reply_to(message,"Фото отсутствует, отправьте новое.")
    # Обработка кнопки запроса к GigaChat
    elif message.text =='Вопрос GigaChat':
        msg = bot.reply_to(message,"Напиши текст запроса для языковой модели.")
        bot.register_next_step_handler(msg, giga) # Передача управления обработчику giga
    # Обработка кнопки FAQ
    elif message.text =='F.A.Q.':
        bot.reply_to(message,"Вы попали в раздел ответов на вопросы, выберите один из вопросов.")
        show_questions(message) # Показать меню вопросов
# Далее обработка конкретных вопросов из FAQ (шаблонные ответы)
    elif message.text == 'О школе':
        response = "Наша школа была основана в 1990 году. В настоящее время у нас обучается 800 учеников. Школа специализируется на углубленном изучении математики и иностранных языков."
        bot.send_message(message.chat.id, response)
    
    elif message.text == 'Поступление':
        response = "Для поступления в 1 класс необходимо подать заявление через портал mos.ru с 1 апреля. Для поступления в профильные классы требуется пройти вступительные испытания."
        bot.send_message(message.chat.id, response)
    elif message.text == 'Столовая':
        response = "Школьная столовая работает с 8:00 до 15:00. Питание организовано по графику. Родители могут пополнять лицевой счет ребенка через портал mos.ru и выбирать меню."
        bot.send_message(message.chat.id, response)
    
    elif message.text == 'Учебные материалы':
        response = "Все учебники предоставляются школой бесплатно. Дополнительные материалы можно найти в школьной библиотеке или на официальном сайте школы в разделе 'Учебные ресурсы'."
        bot.send_message(message.chat.id, response)
    elif message.text == 'Распорядок дня':
        response = "Учебные занятия начинаются в 8:30. Продолжительность урока - 45 минут. После 2-го и 3-го урока большая перемена (20 минут). Окончание занятий зависит от расписания класса."
        bot.send_message(message.chat.id, response)
    
    elif message.text == 'Кружки и секции':
        response = "В школе работают кружки: программирование, робототехника, театральная студия, спортивные секции (баскетбол, волейбол). Запись через портал mos.ru."
        bot.send_message(message.chat.id, response)
    elif message.text == 'Школьная форма':
        response = "Школьная форма обязательна. Цвет - темно-синий. В спортивные дни допускается спортивная форма. Более подробные требования можно найти на сайте школы."
        bot.send_message(message.chat.id, response)
    
    elif message.text == 'Экзамены':
        response = "ГИА проводится в 9 классе, ЕГЭ - в 11 классе. Расписание экзаменов публикуется на официальном сайте школы и на стендах информации."
        bot.send_message(message.chat.id, response)
    
    elif message.text == 'Учебные каникулы':
        response = "Каникулы проводятся 4 раза в год: осенние, зимние, весенние и летние. Точные даты публикуются на сайте школы в начале учебного года."
        bot.send_message(message.chat.id, response)
    elif message.text == 'Контакты администрации':
        response = "Директор: Базылева Лариса Николаевна, тел. +7(495)123-45-67. Приемные дни: вторник и четверг с 15:00 до 18:00. Электронная почта: info@sch1194zg.mskobr.ru"
        bot.send_message(message.chat.id, response)

    # Запуск математической игры
    elif message.text == 'Игра в математику':
       markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
       markup.add("Меню", "Начать!")
       msg = bot.send_message(
           message.chat.id,
           "Добро пожаловать в математический квиз\nнажмите начать",
           reply_markup=markup
       )
       bot.register_next_step_handler(msg, math_game) # Передача управления
    # Обработка кнопки "Начать обучение"
    elif message.text == "Начать обучение":
        user_data = load_user_data()
        user_id = str(message.from_user.id)
        level = user_data[user_id]['level'] # Текущий уровень пользователя
        # если хотите посмотреть все уроки, временно напишите level = 4
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add('Меню')
        # Формирование списка доступных уроков
        avalible_lessons = list(lessons.keys())[0:level+1] #при таком обрезании списка - [0,2)
        for lesson in avalible_lessons:
            markup.add(types.KeyboardButton(lesson))
        msg = bot.send_message(user_id, 'Выберите урок для изучения', reply_markup=markup)
        bot.register_next_step_handler(msg,lesson_selection)  # Обработчик выбора урока
    # Обработка кнопки "Начать тестирование"
    elif message.text == "Начать тестирование":
        user_data = load_user_data()
        user_id = str(message.from_user.id)
        level = user_data[user_id]['level'] # Текущий уровень
        markup = types.ReplyKeyboardMarkup()
        # Создание кнопок для доступных тестов
        for i in range(level+1):
            markup.add(f'{i+1}') # Номера тестов
        markup.add('Меню')
        msg = bot.send_message(user_id,"Выберите тест для прохождения",
                               reply_markup=markup)
        bot.register_next_step_handler(msg, test_mode) # Обработчик тестирования
    # Обработка кнопки "Меню"
    elif message.text == 'Меню':
        show_menu(message)

    # Административные функции
    elif message.text == 'Показать пользователей' and str(message.from_user.id) in admin_id:
        user_data = load_user_data()
        for user in user_data.keys():
            bot.send_message(message.from_user.id,f'Пользователь ID {user}, данные {user_data[user]}')
        bot.send_message(message.from_user.id,f'Всего пользователей - {len(user_data.keys())}')
    elif message.text == 'Удалить всех пользователей' and str(message.from_user.id) in admin_id:
        if os.path.exists('user_data.pkl'):
            os.remove('user_data.pkl') # Удаление файла данных
            bot.send_message(message.from_user.id,f'Файл удалён и создан пустым')
            save_user_data({}) # Создание пустого файла
            Register_menu(message) # Переход к регистрации
        else:
            bot.send_message(message.from_user.id,f'Файл отсутствует')
    elif message.text == 'Изучить тему':
        start_learning_session(message)

# Обработчик получения фото
@bot.message_handler(content_types=['photo']) # обработчик фотографий
def photoes(message):
    # Получение file_id самого большого варианта фото
    file_id = message.photo[-1].file_id #из полученного сообщения берём фото.
    # ID хранится в последнем элементе. С помощью обращения к нему мы получаем file id
    file_info = bot.get_file(file_id) # получение информации о самом файле по его ID
    download_file = bot.download_file(file_info.file_path) # загрузка файла в оперативную память(сохраняем файл на компе
    # Сохранение файла на диск
    with open('name_file.jpg','wb') as new_f: # сохранение файла
        new_f.write(download_file)
    bot.reply_to(message,'Фото сохранено') # отправка уведомления пользователю

@bot.callback_query_handler(func=lambda call: call.data.startswith("learntest_"))
def handle_learning_test_answer(call):
    """Обработка ответов на вопросы теста"""
    chat_id = str(call.message.chat.id)
    session = learning_sessions.get(chat_id)
    if not session or session['stage'] != 'testing':
        return
    
    # print(call.data)
    _, q_idx, a_idx, c_idx = call.data.split('_')
    # print(q_idx,a_idx, c_idx)
    q_idx, a_idx, c_idx = map(int, (q_idx, a_idx, c_idx))
    question = session['questions'][q_idx]
    
    # Формируем ответ
    response_msg = (
        f"{call.message.text}\n\n"
        f" Ваш ответ: {a_idx+1}. {question['options'][a_idx]}\n"
    )
    
    if a_idx+1 == c_idx:
        session['correct_answers'] += 1
        response_msg += " Верно!"
    else:
        response_msg += (
            f" Неверно.\n"
            f" Правильный ответ: {c_idx}. {question['options'][c_idx-1]}"
        )
    
    # Редактируем сообщение
    bot.edit_message_text(
        chat_id=chat_id,
        message_id=session['last_question_msg'],
        text=response_msg
    )
    
    # Следующий вопрос
    send_question_gpt(chat_id, q_idx + 1)

# Запуск бота
bot.polling() # отправка "настроек" в бот и его активация. Без него бот неактивен
