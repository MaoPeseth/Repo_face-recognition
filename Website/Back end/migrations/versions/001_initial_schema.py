"""Initial migration - Create users and students tables with correct column sizes

Revision ID: 001_initial_schema
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create initial database tables — skips any table that already exists."""
    bind = op.get_bind()
    existing = sa.inspect(bind).get_table_names()

    if 'users' not in existing:
        op.create_table(
            'users',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('phoneNumber', sa.String(length=20), nullable=False),
            sa.Column('password_hash', sa.String(length=255), nullable=False),
            sa.Column('role', sa.String(length=50), nullable=False),
            sa.Column('name', sa.String(length=100), nullable=False),
            sa.Column('email', sa.String(length=120), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('phoneNumber'),
            sa.UniqueConstraint('email')
        )
        op.create_index(op.f('ix_users_phoneNumber'), 'users', ['phoneNumber'], unique=True)

    if 'STUDENTS_info' not in existing:
        op.create_table(
            'STUDENTS_info',
            sa.Column('student_id', sa.String(length=50), nullable=False),
            sa.Column('name_en', sa.String(length=100), nullable=False),
            sa.Column('name_kh', sa.String(length=100), nullable=True),
            sa.Column('year', sa.Integer(), nullable=True),
            sa.Column('section', sa.String(length=10), nullable=True),
            sa.Column('contact', sa.String(length=200), nullable=True),
            sa.Column('picture', sa.LargeBinary(), nullable=True),
            sa.Column('picture_mime', sa.String(length=30), nullable=True),
            sa.Column('face_registered', sa.Boolean(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('student_id')
        )

    if 'rooms' not in existing:
        op.create_table(
            'rooms',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('room_name', sa.String(length=20), nullable=False),
            sa.Column('rtsp_url', sa.String(length=255), nullable=False),
            sa.Column('is_active', sa.Boolean(), nullable=True),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('room_name')
        )

    if 'subjects' not in existing:
        op.create_table(
            'subjects',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('subject_code', sa.String(length=20), nullable=False),
            sa.Column('subject_name', sa.String(length=100), nullable=False),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('subject_code')
        )

    if 'schedules' not in existing:
        op.create_table(
            'schedules',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('room_id', sa.Integer(), nullable=False),
            sa.Column('subject_id', sa.Integer(), nullable=False),
            sa.Column('lecturer_id', sa.Integer(), nullable=True),
            sa.Column('year', sa.Integer(), nullable=False),
            sa.Column('section', sa.String(length=10), nullable=False),
            sa.Column('day_of_week', sa.String(length=10), nullable=False),
            sa.Column('start_time', sa.Time(), nullable=False),
            sa.Column('end_time', sa.Time(), nullable=False),
            sa.Column('semester', sa.Integer(), nullable=True),
            sa.Column('academic_year', sa.String(length=20), nullable=True),
            sa.ForeignKeyConstraint(['lecturer_id'], ['users.id']),
            sa.ForeignKeyConstraint(['room_id'], ['rooms.id']),
            sa.ForeignKeyConstraint(['subject_id'], ['subjects.id']),
            sa.PrimaryKeyConstraint('id')
        )

    if 'extra_sessions' not in existing:
        op.create_table(
            'extra_sessions',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('date', sa.Date(), nullable=False),
            sa.Column('room_id', sa.Integer(), nullable=False),
            sa.Column('subject_id', sa.Integer(), nullable=True),
            sa.Column('year', sa.Integer(), nullable=True),
            sa.Column('section', sa.String(length=10), nullable=True),
            sa.Column('start_time', sa.Time(), nullable=False),
            sa.Column('end_time', sa.Time(), nullable=False),
            sa.Column('note', sa.String(length=255), nullable=True),
            sa.Column('created_by', sa.Integer(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['created_by'], ['users.id']),
            sa.ForeignKeyConstraint(['room_id'], ['rooms.id']),
            sa.ForeignKeyConstraint(['subject_id'], ['subjects.id']),
            sa.PrimaryKeyConstraint('id')
        )

    if 'attendance' not in existing:
        op.create_table(
            'attendance',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('schedule_id', sa.Integer(), nullable=False),
            sa.Column('student_id', sa.String(length=50), nullable=False),
            sa.Column('check_in_time', sa.DateTime(), nullable=True),
            sa.Column('status', sa.String(length=20), nullable=True),
            sa.ForeignKeyConstraint(['schedule_id'], ['schedules.id']),
            sa.ForeignKeyConstraint(['student_id'], ['STUDENTS_info.student_id']),
            sa.PrimaryKeyConstraint('id')
        )


def downgrade() -> None:
    op.drop_table('attendance')
    op.drop_table('extra_sessions')
    op.drop_table('schedules')
    op.drop_table('subjects')
    op.drop_table('rooms')
    op.drop_index(op.f('ix_users_phoneNumber'), table_name='users')
    op.drop_table('STUDENTS_info')
    op.drop_table('users')
