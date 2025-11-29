# app.py
# Flask unificado: Auth (MySQL) + CRUD + Calendário + SocketIO chat + Uploads
# Requer: flask, flask_mysqldb, flask_socketio, eventlet, werkzeug

from flask import (
    Flask, render_template, request, redirect, url_for, flash, session,
    jsonify, send_from_directory
)
from flask_mysqldb import MySQL
from flask_socketio import SocketIO, emit, join_room, leave_room
from werkzeug.utils import secure_filename
from functools import wraps
from datetime import datetime
import calendar
import hashlib
import uuid
import os

# ----------------------------
# Configuração do app
# ----------------------------
app = Flask(__name__, static_folder='static', template_folder='templates')
# Troque essa chave por algo secreto em produção
app.config['SECRET_KEY'] = 'troque-essa-chave-por-uma-secreta'
app.secret_key = app.config['SECRET_KEY']

# MySQL (confirme esses dados)
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'Senai@118'
app.config['MYSQL_DB'] = 'sec_db'
mysql = MySQL(app)

# Uploads
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'mp3', 'wav', 'ogg', 'webm'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# SocketIO
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# ----------------------------
# Estado do chat em memória
# ----------------------------
connected_users = {}   # { sid: {username, room, role} }
messages = []          # {id, username, msg, type, url}

# Moderators: users with tipo 'adm' or 'professor' in DB/session
MODERATOR_TYPES = {'adm', 'professor'}

# ----------------------------
# Helpers
# ----------------------------
def _is_api_request():
    return request.path.startswith('/api/')

def _json_or_redirect(payload, code=401):
    if _is_api_request():
        return jsonify(payload), code
    return redirect(url_for('login'))

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def is_moderator_username(username):
    """Fallback check by username string (keeps backward compatibility)."""
    if not username: return False
    return username.lower() in ('admin', 'professor')

def is_moderator_session():
    """Check based on current session tipo (preferred)."""
    tipo = session.get('tipo', '')
    return tipo in MODERATOR_TYPES

def get_role_for_username(username):
    """Determine role by session if available or by username fallback."""
    # If the currently connected HTTP session has tipo, use it.
    if is_moderator_session():
        return 'moderator'
    # Fallback by username content
    return 'moderator' if is_moderator_username(username) else 'user'

# ----------------------------
# Decorators (auth / roles)
# ----------------------------
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'usuario' not in session:
            if _is_api_request():
                return jsonify({"error": "Autenticação necessária."}), 401
            flash("Você precisa estar logado.", "error")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get('tipo') != 'adm':
            if _is_api_request():
                return jsonify({"error": "Acesso somente para administradores!"}), 403
            flash("Acesso somente para administradores!", "error")
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return wrapper

def crud_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        tipo = session.get('tipo')
        if tipo not in ['adm', 'professor']:
            if _is_api_request():
                return jsonify({"error": "Apenas administradores e professores podem gerenciar comunicados."}), 403
            flash("Acesso negado. Apenas administradores e professores podem gerenciar comunicados.", "error")
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return wrapper

# ----------------------------
# Login / Sessão
# ----------------------------
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario = request.form.get('usuario')
        senha = request.form.get('senha')

        if not usuario or not senha:
            flash("Preencha todos os campos!", "error")
            return redirect(url_for('login'))

        senha_hash = hashlib.sha256(senha.encode()).hexdigest()

        cur = mysql.connection.cursor()
        cur.execute("SELECT id, usuario, senha, tipo FROM usuarios WHERE usuario=%s AND senha=%s",
                    (usuario, senha_hash))
        user = cur.fetchone()
        cur.close()

        if user:
            session['id'] = user[0]
            session['usuario'] = user[1]
            session['tipo'] = user[3]
            return redirect('/cadastro' if user[3] == 'adm' else '/home')

        flash("Usuário ou senha incorretos!", "error")

    return render_template('login.html')

# ----------------------------
# Cadastro (admin)
# ----------------------------
@app.route('/cadastro', methods=['GET', 'POST'])
@admin_required
def cadastro():
    if request.method == 'POST':
        usuario = request.form.get('usuario')
        senha = request.form.get('senha')
        tipo = request.form.get('tipo', '').lower()

        if not usuario or not senha:
            flash("Preencha todos os campos!", "error")
            return redirect(url_for('cadastro'))

        if tipo not in ['professor', 'aluno']:
            flash("Tipo inválido!", "error")
            return redirect(url_for('cadastro'))

        senha_hash = hashlib.sha256(senha.encode()).hexdigest()

        cur = mysql.connection.cursor()
        cur.execute("SELECT id FROM usuarios WHERE usuario=%s", (usuario,))
        if cur.fetchone():
            flash("Usuário já existe!", "error")
            cur.close()
            return redirect(url_for('cadastro'))

        cur.execute("INSERT INTO usuarios (usuario, senha, tipo) VALUES (%s, %s, %s)",
                    (usuario, senha_hash, tipo))
        mysql.connection.commit()
        cur.close()

        flash(f"{tipo.capitalize()} cadastrado!", "success")
        return redirect(url_for('cadastro'))

    return render_template("cadastro.html")

# API - deletar usuário
@app.route('/api/usuarios/<int:id>', methods=['DELETE'])
@admin_required
def api_deletar_usuario(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT tipo FROM usuarios WHERE id=%s", (id,))
    user = cur.fetchone()

    if not user:
        cur.close()
        return jsonify({"error": "Usuário não encontrado"}), 404

    if user[0] == 'adm':
        cur.close()
        return jsonify({"error": "Administrador não pode ser deletado"}), 403

    cur.execute("DELETE FROM usuarios WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    return jsonify({"success": True})

# ----------------------------
# Tabela admin
# ----------------------------
@app.route('/tabela')
@admin_required
def tabela():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, usuario, tipo, data_cadastro FROM usuarios WHERE tipo='aluno'")
    alunos = cur.fetchall()
    cur.execute("SELECT id, usuario, tipo, data_cadastro FROM usuarios WHERE tipo='professor'")
    professores = cur.fetchall()
    cur.close()
    return render_template("tabela.html", alunos=alunos, professores=professores)

# ----------------------------
# Calendário e API de tarefas
# ----------------------------
@app.route('/calendario')
@login_required
def calendario():
    ano = request.args.get("ano", datetime.now().year, type=int)
    mes = request.args.get("mes", datetime.now().month, type=int)

    cal = calendar.Calendar(firstweekday=0)
    dias = list(cal.itermonthdays(ano, mes))

    mes_anterior = mes - 1 if mes > 1 else 12
    ano_anterior = ano - 1 if mes == 1 else ano
    mes_proximo = mes + 1 if mes < 12 else 1
    ano_proximo = ano + 1 if mes == 12 else ano

    meses_nome = [
        "Janeiro", "Fevereiro", "Março", "Abril",
        "Maio", "Junho", "Julho", "Agosto",
        "Setembro", "Outubro", "Novembro", "Dezembro"
    ]

    return render_template(
        "calendario.html",
        ano=ano,
        mes=mes,
        nome_mes=meses_nome[mes - 1],
        dias=dias,
        ano_anterior=ano_anterior,
        mes_anterior=mes_anterior,
        ano_proximo=ano_proximo,
        mes_proximo=mes_proximo,
        tarefas={}  # Front-end requisitará via /api/tarefas
    )

@app.route("/api/tarefas")
@login_required
def listar_tarefas():
    ano = request.args.get("ano", type=int)
    mes = request.args.get("mes", type=int)
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, dia, texto FROM calendario WHERE ano=%s AND mes=%s ORDER BY dia", (ano, mes))
    dados = cur.fetchall()
    cur.close()
    tarefas = {}
    for id_, dia, texto in dados:
        dia = str(dia)
        tarefas.setdefault(dia, []).append({"id": id_, "texto": texto})
    return jsonify(tarefas)

@app.route("/api/tarefas", methods=["POST"])
@login_required
def adicionar_tarefa():
    data = request.json
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO calendario (ano, mes, dia, texto) VALUES (%s,%s,%s,%s)",
                (data["ano"], data["mes"], data["dia"], data["texto"]))
    mysql.connection.commit()
    cur.close()
    return jsonify({"success": True})

@app.route("/api/tarefas/<int:id>", methods=["PUT"])
@login_required
def editar_tarefa(id):
    data = request.json
    cur = mysql.connection.cursor()
    cur.execute("UPDATE calendario SET texto=%s WHERE id=%s", (data["texto"], id))
    mysql.connection.commit()
    cur.close()
    return jsonify({"success": True})

@app.route("/api/tarefas/<int:id>", methods=["DELETE"])
@login_required
def deletar_tarefa(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM calendario WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    return jsonify({"success": True})

# ----------------------------
# Páginas estáticas / home
# ----------------------------
@app.route('/home')
@login_required
def home():
    return render_template("home.html")

@app.route('/chats')
@login_required
def chats():
    return render_template('chats.html')

@app.route('/chatM')
@login_required
def chatM():
    return render_template('chatM.html')

@app.route('/sala')
@login_required
def sala():
    return render_template('sala.html', username=session.get('usuario'))


@app.route('/biblioteca')
@login_required
def biblioteca():
    # 🔴 TROQUE pelo IP e porta reais da BIBLIOTECA das suas amigas
    return redirect("http://10.116.233.98:5000")

@app.route('/eventos')
@login_required
def eventos():
    return render_template('eventos.html')

# ----------------------------
# Comunicados CRUD (páginas + API)
# ----------------------------
@app.route('/comunicados')
@login_required
def comunicados():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, titulo, DATE_FORMAT(`data`, '%Y-%m-%d') as data, descricao, prioridade FROM comunicados ORDER BY `data` DESC")
    comunicados = cur.fetchall()
    cur.close()
    return render_template("comunicados.html", comunicados=comunicados, usuario_tipo=session.get('tipo'))

@app.route('/api/comunicados', methods=['POST', 'PUT'])
@crud_required
def api_salvar_comunicado():
    if request.is_json:
        try:
            payload = request.get_json(force=True)
        except:
            return jsonify({"message": "JSON inválido."}), 400
    else:
        payload = {k: request.form.get(k) for k in ['id', 'titulo', 'data', 'prioridade', 'descricao']}

    id_comunicado = payload.get('id') or None
    if not all([payload.get('titulo'), payload.get('data'), payload.get('prioridade'), payload.get('descricao')]):
        return jsonify({"message": "Todos os campos são obrigatórios."}), 400

    cur = mysql.connection.cursor()
    if id_comunicado:
        try:
            id_int = int(id_comunicado)
        except:
            cur.close(); return jsonify({"message": "ID inválido."}), 400
        cur.execute("UPDATE comunicados SET titulo=%s, `data`=%s, prioridade=%s, descricao=%s WHERE id=%s",
                    (payload['titulo'], payload['data'], payload['prioridade'], payload['descricao'], id_int))
        mysql.connection.commit(); cur.close()
        return jsonify({"message": "Comunicado atualizado com sucesso!"})

    cur.execute("INSERT INTO comunicados (titulo, `data`, prioridade, descricao) VALUES (%s,%s,%s,%s)",
                (payload['titulo'], payload['data'], payload['prioridade'], payload['descricao']))
    mysql.connection.commit(); cur.close()
    return jsonify({"message": "Comunicado criado com sucesso!"})

@app.route('/api/comunicados', methods=['GET'])
@login_required
def api_list_comunicados():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, titulo, DATE_FORMAT(`data`, '%Y-%m-%d') as data, descricao, prioridade FROM comunicados ORDER BY `data` DESC")
    rows = cur.fetchall(); cur.close()
    return jsonify([{"id":r[0],"titulo":r[1],"data":r[2],"descricao":r[3],"prioridade":r[4]} for r in rows])

@app.route('/api/comunicados/<int:id>', methods=['GET'])
@login_required
def api_get_comunicado(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, titulo, DATE_FORMAT(`data`,'%Y-%m-%d') as data, prioridade, descricao FROM comunicados WHERE id=%s",(id,))
    row = cur.fetchone(); cur.close()
    if not row: return jsonify({"error":"Comunicado não encontrado"}),404
    return jsonify({"id":row[0],"titulo":row[1],"data":row[2],"prioridade":row[3],"descricao":row[4]})

@app.route('/api/comunicados/<int:id>', methods=['DELETE'])
@crud_required
def api_delete_comunicado(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM comunicados WHERE id=%s",(id,))
    if not cur.fetchone(): cur.close(); return jsonify({"message":"Comunicado não encontrado."}),404
    cur.execute("DELETE FROM comunicados WHERE id=%s",(id,))
    mysql.connection.commit(); cur.close()
    return jsonify({"message":"Comunicado excluído com sucesso!"})

# ----------------------------
# UPLOADS (rota HTTP)
# ----------------------------
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(os.path.abspath(app.config['UPLOAD_FOLDER']), filename)

@app.route('/upload', methods=['POST'])
@login_required
def upload_file():
    """
    Upload via formulário HTTP. Espera:
     - arquivo no campo 'file'
     - opcional: 'username' no form (se quer enviar como outro usuário)
     - opcional: 'type' indicando 'audio', 'image' etc (usado apenas na mensagem)
    """
    if 'file' not in request.files:
        return jsonify({'message': 'Nenhum arquivo na requisição'}), 400

    file = request.files['file']
    # prioridade: username na sessão, senão no form, senão 'Anon'
    username = session.get('usuario') or request.form.get('username') or 'Anon'
    file_type = request.form.get('type', 'file')

    # tenta identificar sala baseada na sessão conectada (se o usuário estiver no chat)
    user_sid = next((sid for sid, info in connected_users.items() if info.get('username') == username), None)
    room = connected_users.get(user_sid, {}).get('room', 'geral')

    if file.filename == '':
        return jsonify({'message': 'Nenhum arquivo selecionado'}), 400

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_ext = filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{uuid.uuid4()}.{file_ext}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(file_path)

        file_url = f'/uploads/{unique_filename}'

        # Mensagem de arquivo
        msg_id = str(uuid.uuid4())
        message_obj = {
            'id': msg_id,
            'username': username,
            'msg': f'Arquivo {file_type} enviado',
            'type': file_type,
            'url': file_url
        }
        messages.append(message_obj)
        # Emite apenas para a sala do usuário
        socketio.emit('message', message_obj, room=room)

        return jsonify({'message': 'Upload bem-sucedido', 'url': file_url}), 200

    return jsonify({'message': 'Tipo de arquivo não permitido'}), 400

# ----------------------------
# SOCKET.IO - eventos do chat
# ----------------------------
@socketio.on('join')
def handle_join(data):
    """
    data: { username, room }
    """
    # Preferir session username se presente (login via HTTP)
    username = session.get('usuario') or data.get('username', 'Anon')
    room = data.get('room', 'geral')

    # Determina role: usar session.tipo quando disponível (mais confiável)
    role = 'moderator' if session.get('tipo') in MODERATOR_TYPES else ('moderator' if is_moderator_username(username) else 'user')

    connected_users[request.sid] = {'username': username, 'room': room, 'role': role}
    join_room(room)

    # envia role apenas para o usuário que entrou
    emit('user_role', {'role': role}, room=request.sid)
    emit('system_message', {'msg': f'{username} entrou no chat.'}, room=room)

    # Atualiza lista global de usuários (broadcast)
    users_list = [{'username': u['username'], 'role': u['role']} for u in connected_users.values()]
    emit('users', users_list, broadcast=True)

    # Envia histórico para o novo usuário
    for m in messages:
        emit('message', m, room=request.sid)

@socketio.on('message')
def handle_message(data):
    """
    data: { msg }
    """
    username = connected_users.get(request.sid, {}).get('username', session.get('usuario', 'Anon'))
    room = connected_users.get(request.sid, {}).get('room', 'geral')
    msg = data.get('msg', '')
    msg_id = str(uuid.uuid4())
    message_obj = {'id': msg_id, 'username': username, 'msg': msg, 'type': 'text', 'url': None}
    messages.append(message_obj)
    emit('message', message_obj, room=room)

@socketio.on('delete_message')
def handle_delete_message(data):
    """
    data: { id }
    Permissões: dono da mensagem ou moderador (session tipo ou username fallback)
    """
    msg_id = data.get('id')
    requester_info = connected_users.get(request.sid, {})
    requester_username = (requester_info.get('username') or session.get('usuario') or '').lower()
    room = requester_info.get('room', 'geral')

    msg_obj = next((m for m in messages if m['id'] == msg_id), None)
    if not msg_obj:
        emit('system_message', {'msg': 'Mensagem não encontrada.'}, room=request.sid)
        return

    # Permissão: dono da msg (comparando lowercase) ou moderador pela sessão/username
    if requester_username == (msg_obj['username'] or '').lower() or session.get('tipo') in MODERATOR_TYPES or is_moderator_username(requester_username):
        try:
            messages.remove(msg_obj)
        except ValueError:
            pass
        emit('delete_message', {'id': msg_id}, room=room)
    else:
        emit('system_message', {'msg': 'Você não tem permissão para apagar essa mensagem.'}, room=request.sid)

@socketio.on('edit_message')
def handle_edit_message(data):
    """
    data: { id, newMsg }
    Só o dono da mensagem pode editar, e apenas se for mensagem de texto.
    """
    msg_id = data.get('id')
    new_msg = data.get('newMsg')
    requester_info = connected_users.get(request.sid, {})
    requester_username = (requester_info.get('username') or session.get('usuario') or '').lower()
    room = requester_info.get('room', 'geral')

    msg_obj = next((m for m in messages if m['id'] == msg_id), None)
    if not msg_obj:
        emit('system_message', {'msg': 'Mensagem não encontrada.'}, room=request.sid)
        return

    if requester_username == (msg_obj.get('username') or '').lower() and msg_obj.get('type') == 'text':
        msg_obj['msg'] = new_msg
        emit('edit_message', {'id': msg_id, 'newMsg': new_msg}, room=room)
    else:
        emit('system_message', {'msg': 'Você não pode editar essa mensagem.'}, room=request.sid)

@socketio.on('remove_user')
def handle_remove_user(data):
    """
    data: { usernameToRemove }
    Apenas moderadores podem remover outros usuários.
    """
    username_to_remove = data.get('usernameToRemove')
    requester_info = connected_users.get(request.sid) or {}
    requester_username = (requester_info.get('username') or session.get('usuario') or '').lower()

    # verificar permissão: session tipo adm/professor OU username 'admin' fallback
    if not (session.get('tipo') in MODERATOR_TYPES or is_moderator_username(requester_username)):
        emit('system_message', {'msg': 'Você não tem permissão para remover usuários.'}, room=request.sid)
        return

    sid_to_remove = None
    for sid, info in connected_users.items():
        if info.get('username') == username_to_remove:
            sid_to_remove = sid
            break

    if sid_to_remove:
        room = connected_users[sid_to_remove].get('room', 'geral')
        # informa ao usuário removido
        emit('system_message', {'msg': 'Você foi removido do chat por um moderador.'}, room=sid_to_remove)
        # desconecta o SID (usar socketio.disconnect)
        try:
            socketio.disconnect(sid_to_remove)
        except Exception:
            pass
        connected_users.pop(sid_to_remove, None)
        emit('system_message', {'msg': f'Usuário {username_to_remove} foi removido do Grupo.❌'}, room=room)
        users_list = [{'username': u['username'], 'role': u['role']} for u in connected_users.values()]
        emit('users', users_list, broadcast=True)
    else:
        emit('system_message', {'msg': f'Usuário {username_to_remove} não encontrado.'}, room=request.sid)

@socketio.on('leave')
def handle_leave():
    info = connected_users.pop(request.sid, None)
    if info:
        username = info.get('username')
        room = info.get('room')
        leave_room(room)
        emit('system_message', {'msg': f'{username} saiu do chat.'}, room=room)
        users_list = [{'username': u['username'], 'role': u['role']} for u in connected_users.values()]
        emit('users', users_list, broadcast=True)

@socketio.on('disconnect')
def handle_disconnect():
    info = connected_users.pop(request.sid, None)
    if info:
        username = info.get('username')
        room = info.get('room')
        emit('system_message', {'msg': f'{username} desconectou.'}, room=room)
        users_list = [{'username': u['username'], 'role': u['role']} for u in connected_users.values()]
        emit('users', users_list, broadcast=True)



# ----------------------------
# Execução
# ----------------------------
if __name__ == '__main__':
    print("Servidor rodando em http://localhost:5000")
    # Usa eventlet por compatibilidade com async_mode='eventlet'
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
