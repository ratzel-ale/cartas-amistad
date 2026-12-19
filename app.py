from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from datetime import datetime
import re

app = Flask(__name__)
app.secret_key = "clave_interna_super_secreta_frasco_corazon"

# Fecha oficial de apertura: 14 de febrero de 2027
FECHA_APERTURA = datetime(2027, 2, 14)

def init_db():
    conn = sqlite3.connect('cartas.db')
    cursor = conn.cursor()
    # Tabla para guardar cada usuario dueño de un frasco y su contraseña
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT UNIQUE NOT NULL,
            nombre_mostrar TEXT NOT NULL,
            clave TEXT NOT NULL
        )
    ''')
    # Tabla para guardar las cartas dentro de cada frasco
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cartas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            destinatario_slug TEXT NOT NULL,
            remitente TEXT NOT NULL,
            mensaje TEXT NOT NULL,
            color TEXT DEFAULT '#ff4d6d'
        )
    ''')
    conn.commit()
    conn.close()

init_db()

def crear_slug(nombre):
    # Convierte "María Pérez" en "maria-perez" para que funcione bien en el link
    texto = nombre.lower().strip()
    texto = re.sub(r'[áàäâ]', 'a', texto)
    texto = re.sub(r'[éèëê]', 'e', texto)
    texto = re.sub(r'[íìïî]', 'i', texto)
    texto = re.sub(r'[óòöô]', 'o', texto)
    texto = re.sub(r'[úùüû]', 'u', texto)
    texto = re.sub(r'[^a-z0-9]+', '-', texto).strip('-')
    return texto or 'amigo'

# 1. PORTADA DE BIENVENIDA (Crear frasco o ver frascos existentes)
@app.route('/', methods=['GET', 'POST'])
def inicio():
    conn = sqlite3.connect('cartas.db')
    cursor = conn.cursor()
    error = None

    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        clave = request.form.get('clave', '').strip()

        if nombre and clave:
            slug_base = crear_slug(nombre)
            slug_final = slug_base
            contador = 1

            # Si ya existe alguien con ese nombre en el link, le agrega un número (ej: maria-2)
            while True:
                cursor.execute('SELECT id FROM usuarios WHERE slug = ?', (slug_final,))
                if not cursor.fetchone():
                    break
                contador += 1
                slug_final = f"{slug_base}-{contador}"

            cursor.execute(
                'INSERT INTO usuarios (slug, nombre_mostrar, clave) VALUES (?, ?, ?)',
                (slug_final, nombre, clave)
            )
            conn.commit()
            conn.close()
            return redirect(url_for('ver_frasco', slug=slug_final))
        else:
            error = "Por favor escribe tu nombre y una contraseña."

    # Obtener lista de frascos creados para mostrarlos en la portada
    cursor.execute('''
        SELECT u.slug, u.nombre_mostrar, COUNT(c.id)
        FROM usuarios u
        LEFT JOIN cartas c ON u.slug = c.destinatario_slug
        GROUP BY u.id
        ORDER BY u.id DESC
    ''')
    frascos = cursor.fetchall()
    conn.close()

    return render_template('inicio.html', frascos=frascos, error=error)

# 2. FRASCO INDIVIDUAL DE CADA USUARIO
@app.route('/frasco/<slug>', methods=['GET', 'POST'])
def ver_frasco(slug):
    conn = sqlite3.connect('cartas.db')
    cursor = conn.cursor()

    cursor.execute('SELECT nombre_mostrar, clave FROM usuarios WHERE slug = ?', (slug,))
    usuario = cursor.fetchone()

    if not usuario:
        conn.close()
        return redirect(url_for('inicio'))

    nombre_mostrar, clave_real = usuario
    error_clave = False
    carta_enviada = False
    llave_sesion = f'desbloqueado_{slug}'

    if request.method == 'POST':
        accion = request.form.get('accion', 'enviar_carta')

        if accion == 'desbloquear':
            clave_ingresada = request.form.get('clave', '').strip()
            if clave_ingresada == clave_real:
                session[llave_sesion] = True
                conn.close()
                return redirect(url_for('ver_frasco', slug=slug))
            else:
                error_clave = True

        elif accion == 'bloquear':
            session.pop(llave_sesion, None)
            conn.close()
            return redirect(url_for('ver_frasco', slug=slug))

        elif accion == 'enviar_carta':
            remitente = request.form['remitente'].strip()
            mensaje = request.form['mensaje'].strip()
            color = request.form['color']

            if remitente and mensaje:
                cursor.execute(
                    'INSERT INTO cartas (destinatario_slug, remitente, mensaje, color) VALUES (?, ?, ?, ?)',
                    (slug, remitente, mensaje, color)
                )
                conn.commit()
                carta_enviada = True

    cursor.execute('SELECT remitente, mensaje, color FROM cartas WHERE destinatario_slug = ?', (slug,))
    cartas = cursor.fetchall()
    conn.close()

    ya_es_fecha = datetime.now() >= FECHA_APERTURA
    desbloqueado = ya_es_fecha and session.get(llave_sesion, False)

    return render_template(
        'frasco.html',
        slug=slug,
        nombre=nombre_mostrar,
        cartas=cartas,
        ya_es_fecha=ya_es_fecha,
        desbloqueado=desbloqueado,
        error_clave=error_clave,
        carta_enviada=carta_enviada
    )

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True)