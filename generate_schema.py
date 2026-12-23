"""Generate MariaDB schema.sql from the SQLAlchemy metadata."""
from sqlalchemy import create_mock_engine
from sqlalchemy.schema import CreateTable,CreateIndex
from sqlalchemy.dialects import mysql
from upi_shield import db
from upi_shield import models

dialect=mysql.dialect()
statements=['CREATE DATABASE IF NOT EXISTS upi_shield_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci','USE upi_shield_db']
for table in db.metadata.sorted_tables:
    sql=str(CreateTable(table).compile(dialect=dialect)).strip()
    sql=sql.replace('updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP','updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP')
    sql=sql.replace('created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL','created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL')
    sql=sql.replace('received_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL','received_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL')
    sql=sql.replace('NUMERIC(12, 2)', 'DECIMAL(12,2)').replace('NUMERIC(12,2)', 'DECIMAL(12,2)')
    sql=sql.replace('ENGINE=InnoDB','')
    sql+=' ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci'
    statements.append(sql)
    for idx in table.indexes: statements.append(str(CreateIndex(idx).compile(dialect=dialect)))
with open('schema.sql','w') as f:
    f.write('-- UPI Shield MariaDB 10.5+ schema. Generated from SQLAlchemy metadata.\n-- Fresh database only. Do not run against existing populated schemas.\n')
    f.write(';\n\n'.join(statements)+';\n')
print('Generated',len(db.metadata.tables),'tables',len(statements),'statements')
