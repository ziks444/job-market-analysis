-- Создание пользователя и базы проекта. Выполняется один раз под суперпользователем postgres:
--   psql -U postgres -h localhost -f sql/00_create_database.sql
-- Пароль пользователя job_market_app запрашивается интерактивно.

\set ON_ERROR_STOP on
CREATE ROLE job_market_app LOGIN;
\password job_market_app

-- template0 + UTF8: русский текст хранится корректно независимо от кодировки Windows
CREATE DATABASE job_market_analysis OWNER job_market_app ENCODING 'UTF8' TEMPLATE template0;
