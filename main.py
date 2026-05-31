from flask import Flask, request, render_template
import psycopg2
from datetime import datetime

app = Flask(__name__)

def get_db():
    conn = psycopg2.connect(
        host = 'localhost',
        database = 'clothe',  #встав своє значення
        user = 'postgres',  #встав своє значення
        password = '1234',  #встав своє значення
        port = 5432
    )
    print("Підключено до бази:", conn.get_dsn_parameters())
    return conn

@app.cli.command("init_database")
def init_db_command():
    with get_db() as conn:
        with conn.cursor() as cur:
            with open('schema.sql', 'r', encoding = 'utf8') as f:
                sql_text = f.read()
                cur.execute(sql_text)
            conn.commit()
        print("База успішно ініціалізована")

@app.cli.command("test_data")
def put_info():
    conn = get_db()
    cur = conn.cursor()
    with open("test.sql", encoding = 'utf8') as file:
        alltext = file.read()
        cur.execute(alltext)
    conn.commit()
    print("В базу успішно додано данні")


@app.route('/')
def index():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM Offers WHERE statuss = 'в опрацюванні'")
    wait = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM Offers WHERE statuss = 'відправлено'")
    drive = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM Offers WHERE statuss = 'прийнято'")
    ready = cur.fetchone()[0]
    return render_template('index.html', wait = wait, drive = drive, ready = ready)

@app.route('/browse')
def browse():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, date, owner_id, addres, statuss  FROM Offers")
    rows = cur.fetchall()
    formatted_rows = []
    for row in rows:
        id_, date, owner_id, addres, statuss = row
        if isinstance(date, datetime):
            print(type(date), date)
            date_str = date.strftime('%d/%m/%Y')
        
        formatted_rows.append((id_, date, owner_id, addres, statuss))
    cur.close()
    conn.close()
    return render_template('browse.html', data = formatted_rows)

@app.route('/one', methods=['GET', 'POST'])
def work_with_one():
    offer = None
    clothes = []
    message = ""
    if request.method == 'POST':
        conn = get_db()
        try:
            cur = conn.cursor()
            offer_id = request.form.get('ID')
            if not offer_id:
                message = "ID замовлення не передано"
            cur.execute("SELECT id, date, owner_id, addres, statuss  FROM Offers WHERE id = %s", (offer_id,))
            row = cur.fetchone()
            if row:
                fdate = row[1].strftime('%Y-%m-%d') if row[1] else None
                offer = (row[0], fdate, row[2], row[3], row[4])
            else:
                message = 'Такого замовлення не існує'
            
            if "edit_offer" in request.form:
                print(offer_id)
                date_str = request.form.get('date')
                owner_id = request.form.get('owner_id')
                addres = request.form.get('addres')
                statuss = request.form.get('statuss')
                allowed_statuses = [
                        'в опрацюванні',
                        'прийнято',
                        'відправлено'
                ]
                if statuss in allowed_statuses:
                    cur.execute("UPDATE Offers SET date = %s, owner_id = %s, addres = %s, statuss = %s WHERE id = %s",
                            (date_str, owner_id, addres, statuss, offer_id,))
                    conn.commit()
                    cur.execute("SELECT id, date, owner_id, addres, statuss  FROM Offers WHERE id = %s", (offer_id,))
                    row = cur.fetchone()
                    if row:
                        fdate = row[1].strftime('%d-%m-%Y') if row[1] else None
                        offer = (row[0], fdate, row[2], row[3], row[4])
                    message = 'Інформацію про замовлення успішно оновлено'
                else:
                    message = "Невірний статус"  
            if "add_clothe" in request.form:
                title = request.form.get('title')
                cur.execute("INSERT INTO Clothe(offer_id, title) VALUES (%s, %s)",
                            (offer_id, title)
                            )
                conn.commit()
                message = 'Товар успішно додано'

            if "edit_clothe" in request.form:
                clothe_id = request.form.get('clothe_id')
                title = request.form.get('title')
                cur.execute("UPDATE Clothe SET title = %s WHERE wear_id = %s",
                            (title, clothe_id))
                conn.commit()
                message = 'Інформацію про товар успішно оновлено'

            if "delete_task" in request.form:
                clothe_id = request.form.get('ID')
                cur.execute("DELETE FROM Clothe WHERE wear_id = %s",
                            (clothe_id,))
                conn.commit()
                message = "Товар успішно видалено"
            
            if "show_clothes" in request.form:
                cur.execute("SELECT * FROM Clothe WHERE offer_id = %s ORDER BY offer_id", (offer_id))
                clothes = cur.fetchall()
            
        
        except Exception as e:
            message = f"Database error: {e}"
        finally:
            cur.close()
            conn.close()

    return render_template("one.html", offer = offer, message = message, clothes = clothes)

@app.route('/delete_offer', methods=['GET', 'POST'])
def delete_offer():
    message = ""
    if request.method == 'POST':
        offer_id = request.form.get('ID')

        if not offer_id:
            message = 'Такого замовлення не існує'
            return render_template('delete.html', message = message)
        
        conn = get_db()
        try:
            cur = conn.cursor()
            cur.execute("SELECT COUNT (*) FROM OFFERS WHERE id = %s", (offer_id,))
            result = cur.fetchone()[0]

            if result == 0:
                message = f"Замовлення з ID {offer_id} не існує"
            else:
                cur.execute("DELETE FROM Offers WHERE id = %s", (offer_id,))
                conn.commit()
                message = f"Замовлення з ID {offer_id} успішно видалено"
        except psycopg2.Error as e:
            message = f"Помилка: {e}"
            conn.rollback()
        finally:
            cur.close()
            conn.close()
    return render_template('delete.html', message = message)

@app.route('/add_offer', methods = ['GET', 'POST'])
def add_offer():
    message = ""
    offer = None
    if request.method == 'POST':
        date_str = request.form.get('date')
        owner_id = request.form.get('owner_id')
        addres = request.form.get('addres')
        statuss = request.form.get('statuss')
        allowed_statuses = [
                        'в опрацюванні',
                        'прийнято',
                        'відправлено'
                ]
        if statuss in allowed_statuses:
            date_obj = None
            if date_str:
                try:
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
                except ValueError:
                    message = 'Неправильно введена дата. Використовуйте РРРР-ММ-ДД'
                    return render_template('add.html', message = message)
            conn = get_db()
            cur = conn.cursor()
            try:
                cur.execute("SELECT COALESCE(MAX(id), 0)FROM Offers")

                cur.execute("INSERT INTO Offers(date, owner_id, addres, statuss) VALUES (%s, %s, %s, %s) RETURNING id",
                        (date_obj, owner_id, addres, statuss))
                id = cur.fetchone()[0]

                cur.execute("INSERT INTO Clothe(offer_id, title) VALUES (%s, %s)",
                        (id, "Тестовий товар"))
            
                offer_id = id
                cur.execute("SELECT date, owner_id, addres, statuss FROM Offers WHERE id = %s", (offer_id,))
                row = cur.fetchone()
                if row:
                    offer = (row[0], row[1], row[2], row[3])
            
                conn.commit()
                message = "Замовлення і тестовий товар додані успішно"
            except psycopg2.Error as e:
                message = f"Помилка: {e}"
                conn.rollback() 
            finally:
                cur.close()
                conn.close()
        else:
            message = "Невірний статус"   
    return render_template('add.html', message = message, offer= offer)

            



if __name__ == "__main__":
    app.run(host='0.0.0.0', port=8080, debug=True)

