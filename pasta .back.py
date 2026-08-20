from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json
import sqlite3
import os
import sys
from datetime import datetime

# Adicionar caminho para importações
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class Database:
    def __init__(self, db_path='data/database.db'):
        os.makedirs('data', exist_ok=True)
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Inicializa o banco de dados com as tabelas necessárias"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Tabela de alunos
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS alunos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    matricula TEXT UNIQUE NOT NULL,
                    curso TEXT DEFAULT 'Ciência de Dados',
                    semestre INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Tabela de projetos
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS projetos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    titulo TEXT NOT NULL,
                    descricao TEXT,
                    aluno_id INTEGER,
                    status TEXT DEFAULT 'Em andamento',
                    data_inicio DATE,
                    data_fim DATE,
                    FOREIGN KEY (aluno_id) REFERENCES alunos(id)
                )
            ''')
            
            # Tabela de notas
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS notas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    aluno_id INTEGER,
                    disciplina TEXT NOT NULL,
                    nota REAL,
                    semestre INTEGER,
                    FOREIGN KEY (aluno_id) REFERENCES alunos(id)
                )
            ''')
            
            # Tabela de frequência
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS frequencia (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    aluno_id INTEGER,
                    data DATE,
                    presente BOOLEAN DEFAULT 1,
                    FOREIGN KEY (aluno_id) REFERENCES alunos(id)
                )
            ''')
            
            conn.commit()
    
    def execute_query(self, query, params=()):
        """Executa query e retorna resultados"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            if query.strip().upper().startswith('SELECT'):
                columns = [description[0] for description in cursor.description]
                results = [dict(zip(columns, row)) for row in cursor.fetchall()]
                return results
            else:
                conn.commit()
                return cursor.rowcount
    
    def get_last_id(self):
        """Retorna o último ID inserido"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT last_insert_rowid()")
            return cursor.fetchone()[0]

class Handler(BaseHTTPRequestHandler):
    db = Database()
    
    def do_OPTIONS(self):
        """Configura CORS"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        """Manipula requisições GET"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        params = parse_qs(parsed_path.query)
        
        # Configurar headers
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        try:
            if path == '/api/alunos':
                response = self.get_alunos(params)
            elif path == '/api/projetos':
                response = self.get_projetos(params)
            elif path == '/api/notas':
                response = self.get_notas(params)
            elif path == '/api/estatisticas':
                response = self.get_estatisticas()
            elif path == '/api/frequencia':
                response = self.get_frequencia(params)
            else:
                response = {'error': 'Rota não encontrada'}
                self.send_response(404)
        except Exception as e:
            response = {'error': str(e)}
            self.send_response(500)
        
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode())
    
    def do_POST(self):
        """Manipula requisições POST"""
        content_length = int(self.headers['Content-Length'])
        post_data = json.loads(self.rfile.read(content_length).decode())
        
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        try:
            if path == '/api/alunos':
                response = self.create_aluno(post_data)
            elif path == '/api/projetos':
                response = self.create_projeto(post_data)
            elif path == '/api/notas':
                response = self.create_nota(post_data)
            elif path == '/api/frequencia':
                response = self.registrar_frequencia(post_data)
            else:
                response = {'error': 'Rota não encontrada'}
                self.send_response(404)
        except Exception as e:
            response = {'error': str(e)}
            self.send_response(500)
        
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode())
    
    def do_PUT(self):
        """Manipula requisições PUT"""
        content_length = int(self.headers['Content-Length'])
        put_data = json.loads(self.rfile.read(content_length).decode())
        
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        try:
            # Extrair ID da URL
            parts = path.split('/')
            if len(parts) > 3:
                resource_id = int(parts[3])
                if '/api/alunos' in path:
                    response = self.update_aluno(resource_id, put_data)
                elif '/api/projetos' in path:
                    response = self.update_projeto(resource_id, put_data)
                else:
                    response = {'error': 'Recurso não encontrado'}
            else:
                response = {'error': 'ID não fornecido'}
        except Exception as e:
            response = {'error': str(e)}
            self.send_response(500)
        
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode())
    
    def do_DELETE(self):
        """Manipula requisições DELETE"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        try:
            parts = path.split('/')
            if len(parts) > 3:
                resource_id = int(parts[3])
                if '/api/alunos' in path:
                    response = self.delete_aluno(resource_id)
                elif '/api/projetos' in path:
                    response = self.delete_projeto(resource_id)
                else:
                    response = {'error': 'Recurso não encontrado'}
            else:
                response = {'error': 'ID não fornecido'}
        except Exception as e:
            response = {'error': str(e)}
            self.send_response(500)
        
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode())
    
    # Métodos para manipulação de dados
    def get_alunos(self, params=None):
        """Retorna lista de alunos"""
        query = "SELECT * FROM alunos"
        if params and 'search' in params:
            search = f"%{params['search'][0]}%"
            query += f" WHERE nome LIKE '{search}' OR email LIKE '{search}'"
        query += " ORDER BY nome"
        return self.db.execute_query(query)
    
    def create_aluno(self, data):
        """Cria novo aluno"""
        query = """
            INSERT INTO alunos (nome, email, matricula, semestre)
            VALUES (?, ?, ?, ?)
        """
        self.db.execute_query(query, (
            data['nome'],
            data['email'],
            data['matricula'],
            data.get('semestre', 1)
        ))
        aluno_id = self.db.get_last_id()
        return {'message': 'Aluno criado com sucesso', 'id': aluno_id}
    
    def update_aluno(self, aluno_id, data):
        """Atualiza dados do aluno"""
        query = """
            UPDATE alunos 
            SET nome = ?, email = ?, semestre = ?
            WHERE id = ?
        """
        self.db.execute_query(query, (
            data.get('nome', ''),
            data.get('email', ''),
            data.get('semestre', 1),
            aluno_id
        ))
        return {'message': 'Aluno atualizado com sucesso'}
    
    def delete_aluno(self, aluno_id):
        """Remove aluno"""
        query = "DELETE FROM alunos WHERE id = ?"
        self.db.execute_query(query, (aluno_id,))
        return {'message': 'Aluno removido com sucesso'}
    
    def get_projetos(self, params=None):
        """Retorna lista de projetos"""
        query = """
            SELECT p.*, a.nome as aluno_nome 
            FROM projetos p
            LEFT JOIN alunos a ON p.aluno_id = a.id
        """
        if params and 'status' in params:
            query += f" WHERE p.status = '{params['status'][0]}'"
        query += " ORDER BY p.data_inicio DESC"
        return self.db.execute_query(query)
    
    def create_projeto(self, data):
        """Cria novo projeto"""
        query = """
            INSERT INTO projetos (titulo, descricao, aluno_id, status, data_inicio)
            VALUES (?, ?, ?, ?, ?)
        """
        self.db.execute_query(query, (
            data['titulo'],
            data.get('descricao', ''),
            data['aluno_id'],
            data.get('status', 'Em andamento'),
            data.get('data_inicio', datetime.now().strftime('%Y-%m-%d'))
        ))
        projeto_id = self.db.get_last_id()
        return {'message': 'Projeto criado com sucesso', 'id': projeto_id}
    
    def update_projeto(self, projeto_id, data):
        """Atualiza dados do projeto"""
        query = """
            UPDATE projetos 
            SET titulo = ?, descricao = ?, status = ?, data_fim = ?
            WHERE id = ?
        """
        self.db.execute_query(query, (
            data.get('titulo', ''),
            data.get('descricao', ''),
            data.get('status', 'Em andamento'),
            data.get('data_fim'),
            projeto_id
        ))
        return {'message': 'Projeto atualizado com sucesso'}
    
    def delete_projeto(self, projeto_id):
        """Remove projeto"""
        query = "DELETE FROM projetos WHERE id = ?"
        self.db.execute_query(query, (projeto_id,))
        return {'message': 'Projeto removido com sucesso'}
    
    def get_notas(self, params=None):
        """Retorna notas dos alunos"""
        query = """
            SELECT n.*, a.nome as aluno_nome 
            FROM notas n
            JOIN alunos a ON n.aluno_id = a.id
        """
        if params and 'aluno_id' in params:
            query += f" WHERE n.aluno_id = {params['aluno_id'][0]}"
        query += " ORDER BY n.semestre DESC, n.disciplina"
        return self.db.execute_query(query)
    
    def create_nota(self, data):
        """Registra nota de aluno"""
        query = """
            INSERT INTO notas (aluno_id, disciplina, nota, semestre)
            VALUES (?, ?, ?, ?)
        """
        self.db.execute_query(query, (
            data['aluno_id'],
            data['disciplina'],
            data['nota'],
            data.get('semestre', 1)
        ))
        nota_id = self.db.get_last_id()
        return {'message': 'Nota registrada com sucesso', 'id': nota_id}
    
    def get_frequencia(self, params=None):
        """Retorna frequência dos alunos"""
        query = """
            SELECT f.*, a.nome as aluno_nome 
            FROM frequencia f
            JOIN alunos a ON f.aluno_id = a.id
        """
        if params and 'aluno_id' in params:
            query += f" WHERE f.aluno_id = {params['aluno_id'][0]}"
        if params and 'data' in params:
            query += f" AND f.data = '{params['data'][0]}'"
        query += " ORDER BY f.data DESC"
        return self.db.execute_query(query)
    
    def registrar_frequencia(self, data):
        """Registra frequência de aluno"""
        query = """
            INSERT INTO frequencia (aluno_id, data, presente)
            VALUES (?, ?, ?)
        """
        self.db.execute_query(query, (
            data['aluno_id'],
            data['data'],
            data.get('presente', True)
        ))
        frequencia_id = self.db.get_last_id()
        return {'message': 'Frequência registrada com sucesso', 'id': frequencia_id}
    
    def get_estatisticas(self):
        """Retorna estatísticas gerais"""
        stats = {}
        
        # Total de alunos
        stats['total_alunos'] = self.db.execute_query("SELECT COUNT(*) as total FROM alunos")[0]['total']
        
        # Total de projetos
        stats['total_projetos'] = self.db.execute_query("SELECT COUNT(*) as total FROM projetos")[0]['total']
        
        # Projetos por status
        stats['projetos_status'] = self.db.execute_query("""
            SELECT status, COUNT(*) as total 
            FROM projetos 
            GROUP BY status
        """)
        
        # Média de notas
        stats['media_notas'] = self.db.execute_query("SELECT AVG(nota) as media FROM notas")[0]['media']
        
        # Alunos por semestre
        stats['alunos_semestre'] = self.db.execute_query("""
            SELECT semestre, COUNT(*) as total 
            FROM alunos 
            GROUP BY semestre 
            ORDER BY semestre
        """)
        
        # Frequência média
        stats['frequencia_media'] = self.db.execute_query("""
            SELECT AVG(CASE WHEN presente = 1 THEN 100 ELSE 0 END) as media 
            FROM frequencia
        """)[0]['media']
        
        return stats

# Exportar handler para Vercel
def handler(event, context):
    # Implementação para Vercel
    pass