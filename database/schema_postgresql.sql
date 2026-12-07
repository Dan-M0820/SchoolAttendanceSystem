-- School Attendance System - PostgreSQL schema (Lab 2)
-- Generated from the SQLAlchemy models. `flask --app app init-db` creates the same tables automatically.
-- Usage: psql -U postgres -d school_attendance -f database/schema_postgresql.sql

CREATE TABLE school_years (
	school_year_id SERIAL NOT NULL, 
	name VARCHAR(20) NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	PRIMARY KEY (school_year_id), 
	UNIQUE (name)
);

CREATE TABLE users (
	user_id SERIAL NOT NULL, 
	username VARCHAR(50) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	full_name VARCHAR(120) NOT NULL, 
	role VARCHAR(20) NOT NULL, 
	is_active_user BOOLEAN NOT NULL, 
	last_login TIMESTAMP WITHOUT TIME ZONE, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (user_id), 
	UNIQUE (username)
);

CREATE TABLE students (
	student_id SERIAL NOT NULL, 
	student_number VARCHAR(20) NOT NULL, 
	first_name VARCHAR(60) NOT NULL, 
	middle_name VARCHAR(60), 
	last_name VARCHAR(60) NOT NULL, 
	gender VARCHAR(10) NOT NULL, 
	birth_date DATE NOT NULL, 
	contact_number VARCHAR(20), 
	status VARCHAR(10) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (student_id), 
	UNIQUE (student_number)
);

CREATE TABLE classes (
	class_id SERIAL NOT NULL, 
	class_code VARCHAR(20) NOT NULL, 
	class_name VARCHAR(100) NOT NULL, 
	grade_level VARCHAR(20) NOT NULL, 
	section VARCHAR(50) NOT NULL, 
	adviser_id INTEGER, 
	school_year_id INTEGER NOT NULL, 
	PRIMARY KEY (class_id), 
	UNIQUE (class_code), 
	FOREIGN KEY(adviser_id) REFERENCES users (user_id), 
	FOREIGN KEY(school_year_id) REFERENCES school_years (school_year_id)
);

CREATE TABLE enrollments (
	enrollment_id SERIAL NOT NULL, 
	student_id INTEGER NOT NULL, 
	class_id INTEGER NOT NULL, 
	date_enrolled DATE NOT NULL, 
	status VARCHAR(15) NOT NULL, 
	PRIMARY KEY (enrollment_id), 
	CONSTRAINT uq_enrollment_student_class UNIQUE (student_id, class_id), 
	FOREIGN KEY(student_id) REFERENCES students (student_id), 
	FOREIGN KEY(class_id) REFERENCES classes (class_id)
);

CREATE TABLE attendance (
	attendance_id SERIAL NOT NULL, 
	student_id INTEGER NOT NULL, 
	class_id INTEGER NOT NULL, 
	attendance_date DATE NOT NULL, 
	subject VARCHAR(60), 
	period VARCHAR(20) NOT NULL, 
	status VARCHAR(1) NOT NULL, 
	remarks VARCHAR(255), 
	recorded_by INTEGER, 
	recorded_at TIMESTAMP WITHOUT TIME ZONE, 
	updated_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (attendance_id), 
	CONSTRAINT uq_attendance_student_class_date UNIQUE (student_id, class_id, attendance_date), 
	CONSTRAINT ck_attendance_status CHECK (status IN ('P','A','L','E')), 
	FOREIGN KEY(student_id) REFERENCES students (student_id), 
	FOREIGN KEY(class_id) REFERENCES classes (class_id), 
	FOREIGN KEY(recorded_by) REFERENCES users (user_id)
);

CREATE INDEX ix_attendance_attendance_date ON attendance (attendance_date);

CREATE TABLE absence_records (
	absence_id SERIAL NOT NULL, 
	attendance_id INTEGER NOT NULL, 
	student_id INTEGER NOT NULL, 
	class_id INTEGER NOT NULL, 
	absence_date DATE NOT NULL, 
	status VARCHAR(10) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (absence_id), 
	UNIQUE (attendance_id), 
	FOREIGN KEY(attendance_id) REFERENCES attendance (attendance_id), 
	FOREIGN KEY(student_id) REFERENCES students (student_id), 
	FOREIGN KEY(class_id) REFERENCES classes (class_id)
);

CREATE INDEX ix_absence_records_absence_date ON absence_records (absence_date);

CREATE TABLE excuses (
	excuse_id SERIAL NOT NULL, 
	absence_id INTEGER NOT NULL, 
	student_id INTEGER NOT NULL, 
	reason VARCHAR(60) NOT NULL, 
	remarks TEXT, 
	attachment VARCHAR(255), 
	status VARCHAR(10) NOT NULL, 
	submitted_by INTEGER, 
	submitted_at TIMESTAMP WITHOUT TIME ZONE, 
	reviewed_by INTEGER, 
	reviewed_at TIMESTAMP WITHOUT TIME ZONE, 
	review_remarks VARCHAR(255), 
	PRIMARY KEY (excuse_id), 
	FOREIGN KEY(absence_id) REFERENCES absence_records (absence_id), 
	FOREIGN KEY(student_id) REFERENCES students (student_id), 
	FOREIGN KEY(submitted_by) REFERENCES users (user_id), 
	FOREIGN KEY(reviewed_by) REFERENCES users (user_id)
);

CREATE TABLE attendance_settings (
	setting_id SERIAL NOT NULL, 
	key VARCHAR(50) NOT NULL, 
	value VARCHAR(100) NOT NULL, 
	description VARCHAR(255), 
	PRIMARY KEY (setting_id), 
	UNIQUE (key)
);
