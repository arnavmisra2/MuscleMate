"""Initial MuscleMate schema baseline."""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('login_failures',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('scope', sa.String(16), nullable=False),
        sa.Column('subject_hash', sa.String(64), nullable=False),
        sa.Column('failed_at', sa.DateTime(), nullable=False),
    )

    op.create_index('ix_login_failures_failed_at', 'login_failures', ['failed_at'], unique=False)
    op.create_index('ix_login_failures_scope_subject_time', 'login_failures', ['scope', 'subject_hash', 'failed_at'], unique=False)

    op.create_table('membership_plans',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(80), nullable=False),
        sa.Column('description', sa.String(255), nullable=False),
        sa.Column('duration_days', sa.Integer(), nullable=False),
        sa.Column('price', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('name'),
    )

    op.create_table('users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('role', sa.Enum('owner', 'trainer', 'client', name='role'), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )

    op.create_index('ix_users_email', 'users', ['email'], unique=True)

    op.create_table('food_items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('created_by_id', sa.Integer()),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('calories_per_100g', sa.Float(), nullable=False),
        sa.Column('protein_per_100g', sa.Float(), nullable=False),
        sa.Column('carbs_per_100g', sa.Float(), nullable=False),
        sa.Column('fat_per_100g', sa.Float(), nullable=False),
        sa.Column('is_template', sa.Boolean(), nullable=False),
        sa.Column('source', sa.String(160), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['created_by_id'], ['users.id']),
    )

    op.create_index('ix_food_items_created_by_id', 'food_items', ['created_by_id'], unique=False)
    op.create_index('ix_food_items_is_template', 'food_items', ['is_template'], unique=False)
    op.create_index('ix_food_items_name', 'food_items', ['name'], unique=False)
    op.create_index('ix_food_items_visibility_name', 'food_items', ['is_template', 'created_by_id', 'name'], unique=False)

    op.create_table('gym_classes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('title', sa.String(100), nullable=False),
        sa.Column('description', sa.String(500), nullable=False),
        sa.Column('starts_at', sa.DateTime(), nullable=False),
        sa.Column('duration_minutes', sa.Integer(), nullable=False),
        sa.Column('capacity', sa.Integer(), nullable=False),
        sa.Column('location', sa.String(100), nullable=False),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('created_by_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['created_by_id'], ['users.id']),
    )

    op.create_index('ix_gym_classes_starts_at', 'gym_classes', ['starts_at'], unique=False)
    op.create_index('ix_gym_classes_status', 'gym_classes', ['status'], unique=False)

    op.create_table('memberships',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('member_id', sa.Integer(), nullable=False),
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('plan_name', sa.String(80), nullable=False),
        sa.Column('price', sa.Integer(), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('cancelled_at', sa.DateTime()),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['member_id'], ['users.id']),
        sa.ForeignKeyConstraint(['plan_id'], ['membership_plans.id']),
    )

    op.create_index('ix_memberships_member_id', 'memberships', ['member_id'], unique=False)

    op.create_table('nutrition_profiles',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('member_id', sa.Integer(), nullable=False),
        sa.Column('age', sa.Integer(), nullable=False),
        sa.Column('formula_sex', sa.String(12), nullable=False),
        sa.Column('height_cm', sa.Float(), nullable=False),
        sa.Column('weight_kg', sa.Float(), nullable=False),
        sa.Column('activity_level', sa.String(16), nullable=False),
        sa.Column('goal', sa.String(16), nullable=False),
        sa.Column('protein_g_per_kg', sa.Float(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['member_id'], ['users.id']),
        sa.UniqueConstraint('member_id', name='uq_nutrition_profile_member'),
    )

    op.create_index('ix_nutrition_profiles_member_id', 'nutrition_profiles', ['member_id'], unique=False)

    op.create_table('trainer_client_assignments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('trainer_id', sa.Integer(), nullable=False),
        sa.Column('client_id', sa.Integer(), nullable=False),
        sa.Column('assigned_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['client_id'], ['users.id']),
        sa.ForeignKeyConstraint(['trainer_id'], ['users.id']),
        sa.UniqueConstraint('client_id', name='uq_trainer_assignment_client'),
    )

    op.create_index('ix_trainer_assignments_trainer', 'trainer_client_assignments', ['trainer_id'], unique=False)
    op.create_index('ix_trainer_client_assignments_client_id', 'trainer_client_assignments', ['client_id'], unique=False)

    op.create_table('workout_plans',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('created_by_id', sa.Integer()),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('goal', sa.String(100), nullable=False),
        sa.Column('duration_days', sa.Integer(), nullable=False),
        sa.Column('is_template', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['created_by_id'], ['users.id']),
    )

    op.create_index('ix_workout_plans_created_by_id', 'workout_plans', ['created_by_id'], unique=False)
    op.create_index('ix_workout_plans_is_template', 'workout_plans', ['is_template'], unique=False)
    op.create_index('ix_workout_plans_visibility', 'workout_plans', ['is_template', 'created_by_id'], unique=False)

    op.create_table('workout_sessions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('member_id', sa.Integer(), nullable=False),
        sa.Column('training_date', sa.Date(), nullable=False),
        sa.Column('notes', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['member_id'], ['users.id']),
    )

    op.create_index('ix_workout_sessions_member_date', 'workout_sessions', ['member_id', 'training_date'], unique=False)
    op.create_index('ix_workout_sessions_member_id', 'workout_sessions', ['member_id'], unique=False)
    op.create_index('ix_workout_sessions_training_date', 'workout_sessions', ['training_date'], unique=False)

    op.create_table('attendance',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('member_id', sa.Integer(), nullable=False),
        sa.Column('membership_id', sa.Integer(), nullable=False),
        sa.Column('checked_in_by_id', sa.Integer(), nullable=False),
        sa.Column('checked_in_on', sa.Date(), nullable=False),
        sa.Column('checked_in_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['checked_in_by_id'], ['users.id']),
        sa.ForeignKeyConstraint(['membership_id'], ['memberships.id']),
        sa.ForeignKeyConstraint(['member_id'], ['users.id']),
        sa.UniqueConstraint('member_id', 'checked_in_on', name='uq_attendance_member_day'),
    )

    op.create_index('ix_attendance_checked_in_on', 'attendance', ['checked_in_on'], unique=False)
    op.create_index('ix_attendance_day_time', 'attendance', ['checked_in_on', 'checked_in_at'], unique=False)
    op.create_index('ix_attendance_member_id', 'attendance', ['member_id'], unique=False)

    op.create_table('class_enrollments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('class_id', sa.Integer(), nullable=False),
        sa.Column('member_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['class_id'], ['gym_classes.id']),
        sa.ForeignKeyConstraint(['member_id'], ['users.id']),
        sa.UniqueConstraint('class_id', 'member_id', name='uq_class_enrollment_member'),
    )

    op.create_index('ix_class_enrollments_class_id', 'class_enrollments', ['class_id'], unique=False)
    op.create_index('ix_class_enrollments_class_status', 'class_enrollments', ['class_id', 'status'], unique=False)
    op.create_index('ix_class_enrollments_member_id', 'class_enrollments', ['member_id'], unique=False)
    op.create_index('ix_class_enrollments_status', 'class_enrollments', ['status'], unique=False)

    op.create_table('food_log_entries',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('member_id', sa.Integer(), nullable=False),
        sa.Column('food_id', sa.Integer(), nullable=False),
        sa.Column('logged_on', sa.Date(), nullable=False),
        sa.Column('meal_type', sa.String(16), nullable=False),
        sa.Column('quantity_g', sa.Float(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['member_id'], ['users.id']),
        sa.ForeignKeyConstraint(['food_id'], ['food_items.id']),
    )

    op.create_index('ix_food_log_entries_food_id', 'food_log_entries', ['food_id'], unique=False)
    op.create_index('ix_food_log_entries_logged_on', 'food_log_entries', ['logged_on'], unique=False)
    op.create_index('ix_food_log_entries_meal_type', 'food_log_entries', ['meal_type'], unique=False)
    op.create_index('ix_food_log_entries_member_id', 'food_log_entries', ['member_id'], unique=False)
    op.create_index('ix_food_log_member_day', 'food_log_entries', ['member_id', 'logged_on'], unique=False)
    op.create_index('ix_food_log_member_meal_day', 'food_log_entries', ['member_id', 'logged_on', 'meal_type'], unique=False)

    op.create_table('member_workout_plans',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('member_id', sa.Integer(), nullable=False),
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('started_on', sa.Date(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['plan_id'], ['workout_plans.id']),
        sa.ForeignKeyConstraint(['member_id'], ['users.id']),
        sa.UniqueConstraint('member_id', name='uq_member_active_workout_plan'),
    )

    op.create_index('ix_member_workout_plans_member_id', 'member_workout_plans', ['member_id'], unique=False)
    op.create_index('ix_member_workout_plans_plan_id', 'member_workout_plans', ['plan_id'], unique=False)

    op.create_table('payments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('membership_id', sa.Integer(), nullable=False),
        sa.Column('amount', sa.Integer(), nullable=False),
        sa.Column('method', sa.String(16), nullable=False),
        sa.Column('paid_on', sa.Date(), nullable=False),
        sa.Column('note', sa.String(255), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['membership_id'], ['memberships.id']),
    )

    op.create_index('ix_payments_membership_id', 'payments', ['membership_id'], unique=False)
    op.create_index('ix_payments_paid_on', 'payments', ['paid_on'], unique=False)
    op.create_index('ix_payments_paid_on_membership', 'payments', ['paid_on', 'membership_id'], unique=False)

    op.create_table('workout_entries',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('exercise_name', sa.String(100), nullable=False),
        sa.Column('sets', sa.Integer(), nullable=False),
        sa.Column('reps', sa.Integer(), nullable=False),
        sa.Column('weight_kg', sa.Float(), nullable=False),
        sa.ForeignKeyConstraint(['session_id'], ['workout_sessions.id'], ondelete='CASCADE'),
    )

    op.create_index('ix_workout_entries_exercise_name', 'workout_entries', ['exercise_name'], unique=False)
    op.create_index('ix_workout_entries_session_exercise', 'workout_entries', ['session_id', 'exercise_name'], unique=False)
    op.create_index('ix_workout_entries_session_id', 'workout_entries', ['session_id'], unique=False)

    op.create_table('workout_plan_days',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('day_number', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(100), nullable=False),
        sa.Column('focus', sa.String(120), nullable=False),
        sa.Column('is_rest_day', sa.Boolean(), nullable=False),
        sa.Column('notes', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['plan_id'], ['workout_plans.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('plan_id', 'day_number', name='uq_workout_plan_day_number'),
    )

    op.create_index('ix_workout_plan_days_plan_day', 'workout_plan_days', ['plan_id', 'day_number'], unique=False)
    op.create_index('ix_workout_plan_days_plan_id', 'workout_plan_days', ['plan_id'], unique=False)

    op.create_table('workout_plan_exercises',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('day_id', sa.Integer(), nullable=False),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('exercise_name', sa.String(100), nullable=False),
        sa.Column('sets', sa.Integer(), nullable=False),
        sa.Column('reps', sa.String(30), nullable=False),
        sa.Column('rest_seconds', sa.Integer()),
        sa.Column('notes', sa.String(250), nullable=False),
        sa.ForeignKeyConstraint(['day_id'], ['workout_plan_days.id'], ondelete='CASCADE'),
    )

    op.create_index('ix_workout_plan_exercises_day_id', 'workout_plan_exercises', ['day_id'], unique=False)
    op.create_index('ix_workout_plan_exercises_day_order', 'workout_plan_exercises', ['day_id', 'order_index'], unique=False)


def downgrade() -> None:
    op.drop_table('workout_plan_exercises')
    op.drop_table('workout_plan_days')
    op.drop_table('workout_entries')
    op.drop_table('payments')
    op.drop_table('member_workout_plans')
    op.drop_table('food_log_entries')
    op.drop_table('class_enrollments')
    op.drop_table('attendance')
    op.drop_table('workout_sessions')
    op.drop_table('workout_plans')
    op.drop_table('trainer_client_assignments')
    op.drop_table('nutrition_profiles')
    op.drop_table('memberships')
    op.drop_table('gym_classes')
    op.drop_table('food_items')
    op.drop_table('users')
    op.drop_table('membership_plans')
    op.drop_table('login_failures')
