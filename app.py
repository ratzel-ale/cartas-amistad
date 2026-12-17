from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import datetime

app = Flask(__name__)

# Fecha en la que se abren las cartas (Año, Mes, Día)
FECHA_APERTURA = datetime(2027, 2, 14)

# Función para conectar y crear la tabla en la base de datos si no existe
def init_db():
    conn = sqlite3.connect('cartas.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cartas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            destinatario TEXT NOT NULL,
            remitente TEXT NOT NULL,
            mensaje TEXT NOT NULL,
            color TEXT DEFAULT '#ff4d6d'
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Ruta principal (ej: tuweb.com/buzon/maria)
@app.route('/buzon/<nombre_usuario>', methods=['GET', 'POST'])
def ver_buzon(nombre_usuario):
    conn = sqlite3.connect('cartas.db')
    cursor = conn.cursor()

    # Si un amigo envía una carta nueva
    if request.method == 'POST':
        remitente = request.form['remitente']
        mensaje = request.form['mensaje']
        color = request.form['color']
        
        cursor.execute(
            'INSERT INTO cartas (destinatario, remitente, mensaje, color) VALUES (?, ?, ?, ?)',
            (nombre_usuario.lower(), remitente, mensaje, color)
        )
        conn.commit()
        conn.close()
        return redirect(url_for('ver_buzon', nombre_usuario=nombre_usuario))

    # Consultar todas las cartas guardadas para este usuario
    cursor.execute('SELECT remitente, mensaje, color FROM cartas WHERE destinatario = ?', (nombre_usuario.lower(),))
    cartas = cursor.fetchall()
    conn.close()

    # Verificar si ya llegó el 14 de febrero
    ya_es_fecha = datetime.now() >= FECHA_APERTURA

    return render_template(
        'index.html',
        usuario=nombre_usuario,
        cartas=cartas,
        ya_es_fecha=ya_es_fecha
    )

# Redirigir la página de inicio a un buzón de prueba
@app.route('/')
def inicio():
    return redirect(url_for('ver_buzon', nombre_usuario='mi-buzon'))

if __name__ == '__main__':
    app.run(debug=True)
