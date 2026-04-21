import sqlite3
import os
from datetime import datetime


class DatabaseManager:
    def __init__(self, db_name='contacts.db'):
        self.db_name = db_name
        self.db_path = self._get_db_path()
        self._init_database()

    def _get_db_path(self):
        if os.path.isabs(self.db_name):
            return self.db_name
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), self.db_name)

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _init_database(self):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT,
                mobile TEXT,
                email TEXT,
                address TEXT,
                company TEXT,
                position TEXT,
                birthday DATE,
                note TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS contact_groups (
                contact_id INTEGER,
                group_id INTEGER,
                PRIMARY KEY (contact_id, group_id),
                FOREIGN KEY (contact_id) REFERENCES contacts (id) ON DELETE CASCADE,
                FOREIGN KEY (group_id) REFERENCES groups (id) ON DELETE CASCADE
            )
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_contacts_name ON contacts(name)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_contacts_phone ON contacts(phone)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_contacts_mobile ON contacts(mobile)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_contacts_email ON contacts(email)
        ''')

        default_groups = [
            ('家人', '家庭成员'),
            ('朋友', '朋友关系'),
            ('同事', '工作同事'),
            ('客户', '业务客户')
        ]

        for group_name, description in default_groups:
            try:
                cursor.execute('''
                    INSERT OR IGNORE INTO groups (name, description)
                    VALUES (?, ?)
                ''', (group_name, description))
            except sqlite3.IntegrityError:
                pass

        conn.commit()
        conn.close()

    def add_contact(self, contact_data, group_ids=None):
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT INTO contacts (name, phone, mobile, email, address, 
                                     company, position, birthday, note)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                contact_data.get('name'),
                contact_data.get('phone'),
                contact_data.get('mobile'),
                contact_data.get('email'),
                contact_data.get('address'),
                contact_data.get('company'),
                contact_data.get('position'),
                contact_data.get('birthday'),
                contact_data.get('note')
            ))

            contact_id = cursor.lastrowid

            if group_ids:
                for group_id in group_ids:
                    cursor.execute('''
                        INSERT OR IGNORE INTO contact_groups (contact_id, group_id)
                        VALUES (?, ?)
                    ''', (contact_id, group_id))

            conn.commit()
            return contact_id
        except sqlite3.Error as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def update_contact(self, contact_id, contact_data, group_ids=None):
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                UPDATE contacts 
                SET name=?, phone=?, mobile=?, email=?, address=?, 
                    company=?, position=?, birthday=?, note=?,
                    updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            ''', (
                contact_data.get('name'),
                contact_data.get('phone'),
                contact_data.get('mobile'),
                contact_data.get('email'),
                contact_data.get('address'),
                contact_data.get('company'),
                contact_data.get('position'),
                contact_data.get('birthday'),
                contact_data.get('note'),
                contact_id
            ))

            if group_ids is not None:
                cursor.execute('''
                    DELETE FROM contact_groups WHERE contact_id=?
                ''', (contact_id,))

                for group_id in group_ids:
                    cursor.execute('''
                        INSERT OR IGNORE INTO contact_groups (contact_id, group_id)
                        VALUES (?, ?)
                    ''', (contact_id, group_id))

            conn.commit()
            return True
        except sqlite3.Error as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def delete_contact(self, contact_id):
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                DELETE FROM contact_groups WHERE contact_id=?
            ''', (contact_id,))

            cursor.execute('''
                DELETE FROM contacts WHERE id=?
            ''', (contact_id,))

            conn.commit()
            return True
        except sqlite3.Error as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def get_contact_by_id(self, contact_id):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT c.*, GROUP_CONCAT(g.name) as groups
            FROM contacts c
            LEFT JOIN contact_groups cg ON c.id = cg.contact_id
            LEFT JOIN groups g ON cg.group_id = g.id
            WHERE c.id = ?
            GROUP BY c.id
        ''', (contact_id,))

        row = cursor.fetchone()
        conn.close()

        if row:
            return self._row_to_dict(row)
        return None

    def get_all_contacts(self, group_id=None):
        conn = self._get_connection()
        cursor = conn.cursor()

        if group_id:
            cursor.execute('''
                SELECT c.*, GROUP_CONCAT(g.name) as groups
                FROM contacts c
                JOIN contact_groups cg ON c.id = cg.contact_id
                LEFT JOIN groups g ON cg.group_id = g.id
                WHERE cg.group_id = ?
                GROUP BY c.id
                ORDER BY c.name
            ''', (group_id,))
        else:
            cursor.execute('''
                SELECT c.*, GROUP_CONCAT(g.name) as groups
                FROM contacts c
                LEFT JOIN contact_groups cg ON c.id = cg.contact_id
                LEFT JOIN groups g ON cg.group_id = g.id
                GROUP BY c.id
                ORDER BY c.name
            ''')

        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_dict(row) for row in rows]

    def search_contacts(self, keyword, group_id=None):
        conn = self._get_connection()
        cursor = conn.cursor()

        search_pattern = f'%{keyword}%'

        if group_id:
            cursor.execute('''
                SELECT DISTINCT c.*, GROUP_CONCAT(g.name) as groups
                FROM contacts c
                JOIN contact_groups cg ON c.id = cg.contact_id
                LEFT JOIN groups g ON cg.group_id = g.id
                WHERE cg.group_id = ? AND (
                    c.name LIKE ? OR c.phone LIKE ? OR c.mobile LIKE ? OR
                    c.email LIKE ? OR c.address LIKE ? OR c.company LIKE ? OR
                    c.note LIKE ?
                )
                GROUP BY c.id
                ORDER BY c.name
            ''', (group_id, search_pattern, search_pattern, search_pattern,
                  search_pattern, search_pattern, search_pattern, search_pattern))
        else:
            cursor.execute('''
                SELECT DISTINCT c.*, GROUP_CONCAT(g.name) as groups
                FROM contacts c
                LEFT JOIN contact_groups cg ON c.id = cg.contact_id
                LEFT JOIN groups g ON cg.group_id = g.id
                WHERE c.name LIKE ? OR c.phone LIKE ? OR c.mobile LIKE ? OR
                      c.email LIKE ? OR c.address LIKE ? OR c.company LIKE ? OR
                      c.note LIKE ?
                GROUP BY c.id
                ORDER BY c.name
            ''', (search_pattern, search_pattern, search_pattern,
                  search_pattern, search_pattern, search_pattern, search_pattern))

        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_dict(row) for row in rows]

    def get_all_groups(self):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, name, description, created_at
            FROM groups
            ORDER BY id
        ''')

        rows = cursor.fetchall()
        conn.close()

        groups = []
        for row in rows:
            groups.append({
                'id': row[0],
                'name': row[1],
                'description': row[2],
                'created_at': row[3]
            })

        return groups

    def get_group_by_id(self, group_id):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, name, description, created_at
            FROM groups
            WHERE id = ?
        ''', (group_id,))

        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                'id': row[0],
                'name': row[1],
                'description': row[2],
                'created_at': row[3]
            }
        return None

    def get_group_by_name(self, name):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, name, description, created_at
            FROM groups
            WHERE name = ?
        ''', (name,))

        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                'id': row[0],
                'name': row[1],
                'description': row[2],
                'created_at': row[3]
            }
        return None

    def get_contacts_count(self, group_id=None):
        conn = self._get_connection()
        cursor = conn.cursor()

        if group_id:
            cursor.execute('''
                SELECT COUNT(DISTINCT c.id)
                FROM contacts c
                JOIN contact_groups cg ON c.id = cg.contact_id
                WHERE cg.group_id = ?
            ''', (group_id,))
        else:
            cursor.execute('''
                SELECT COUNT(*) FROM contacts
            ''')

        count = cursor.fetchone()[0]
        conn.close()

        return count

    def get_duplicate_contacts(self):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT c1.id, c1.name, c1.phone, c1.mobile, c1.email,
                   c2.id as duplicate_id, c2.name as duplicate_name,
                   c2.phone as duplicate_phone, c2.mobile as duplicate_mobile,
                   c2.email as duplicate_email
            FROM contacts c1
            JOIN contacts c2 ON c1.id < c2.id
            WHERE (c1.name = c2.name AND c1.name IS NOT NULL)
               OR (c1.phone = c2.phone AND c1.phone IS NOT NULL AND c1.phone != '')
               OR (c1.mobile = c2.mobile AND c1.mobile IS NOT NULL AND c1.mobile != '')
               OR (c1.email = c2.email AND c1.email IS NOT NULL AND c1.email != '')
        ''')

        rows = cursor.fetchall()
        conn.close()

        duplicates = []
        for row in rows:
            duplicates.append({
                'contact1': {
                    'id': row[0],
                    'name': row[1],
                    'phone': row[2],
                    'mobile': row[3],
                    'email': row[4]
                },
                'contact2': {
                    'id': row[5],
                    'name': row[6],
                    'phone': row[7],
                    'mobile': row[8],
                    'email': row[9]
                }
            })

        return duplicates

    def merge_contacts(self, keep_id, merge_ids):
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            keep_contact = self.get_contact_by_id(keep_id)
            if not keep_contact:
                raise ValueError(f"Contact with id {keep_id} not found")

            for merge_id in merge_ids:
                if merge_id == keep_id:
                    continue

                merge_contact = self.get_contact_by_id(merge_id)
                if not merge_contact:
                    continue

                for field in ['phone', 'mobile', 'email', 'address', 
                            'company', 'position', 'birthday', 'note']:
                    if not keep_contact.get(field) and merge_contact.get(field):
                        cursor.execute(f'''
                            UPDATE contacts SET {field} = ? WHERE id = ?
                        ''', (merge_contact.get(field), keep_id))

                cursor.execute('''
                    SELECT group_id FROM contact_groups WHERE contact_id = ?
                ''', (merge_id,))
                groups = cursor.fetchall()

                for (group_id,) in groups:
                    cursor.execute('''
                        INSERT OR IGNORE INTO contact_groups (contact_id, group_id)
                        VALUES (?, ?)
                    ''', (keep_id, group_id))

                cursor.execute('''
                    DELETE FROM contacts WHERE id = ?
                ''', (merge_id,))

            conn.commit()
            return True
        except sqlite3.Error as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def _row_to_dict(self, row):
        return {
            'id': row[0],
            'name': row[1],
            'phone': row[2],
            'mobile': row[3],
            'email': row[4],
            'address': row[5],
            'company': row[6],
            'position': row[7],
            'birthday': row[8],
            'note': row[9],
            'created_at': row[10],
            'updated_at': row[11],
            'groups': row[12] if row[12] else ''
        }
