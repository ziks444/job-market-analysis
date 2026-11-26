-- Аналитические витрины поверх таблиц vacancies / skills / vacancy_skills.
-- Каждая витрина — представление (VIEW), считается отдельно по каждому поисковому запросу (query).
-- Скрипт можно запускать повторно: представления пересоздаются.

DROP VIEW IF EXISTS mart_top_employers, mart_daily_publications, mart_entry_level,
    mart_skill_salary_premium, mart_top_skills, mart_salary_by_work_format,
    mart_salary_by_experience, v_vacancies;


-- Базовое представление: вакансия + признаки, которые нужны всем витринам
CREATE VIEW v_vacancies AS
SELECT
    v.*,
    COALESCE(v.query, 'без запроса') AS search_query,
    -- Зарплату в витринах считаем только помесячную (сдельная «за проект» не сравнима)
    CASE WHEN v.salary_period IS DISTINCT FROM 'проект' THEN v.salary_avg_rub END AS salary,
    CASE
        WHEN v.work_format ILIKE '%удал%' THEN 'можно удалённо'
        WHEN v.work_format ILIKE '%гибрид%' THEN 'гибрид'
        WHEN v.work_format ILIKE '%месте работодателя%' THEN 'офис'
        ELSE 'не указан'
    END AS work_format_group,
    CASE v.experience
        WHEN 'не требуется' THEN 1
        WHEN '1–3 года' THEN 2
        WHEN '3–6 лет' THEN 3
        WHEN 'более 6 лет' THEN 4
        ELSE 5
    END AS experience_order
FROM vacancies v;


-- 1. Зарплаты по требуемому опыту: квартили и медиана
CREATE VIEW mart_salary_by_experience AS
SELECT
    search_query,
    experience,
    COUNT(*)                                                           AS vacancies,
    COUNT(salary)                                                      AS with_salary,
    ROUND(100.0 * COUNT(salary) / COUNT(*), 1)                         AS with_salary_pct,
    PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY salary)::INT          AS salary_p25,
    PERCENTILE_CONT(0.5)  WITHIN GROUP (ORDER BY salary)::INT          AS salary_median,
    PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY salary)::INT          AS salary_p75
FROM v_vacancies
GROUP BY search_query, experience, experience_order
ORDER BY search_query, experience_order;


-- 2. Зарплаты и доля вакансий по формату работы
CREATE VIEW mart_salary_by_work_format AS
SELECT
    search_query,
    work_format_group,
    COUNT(*)                                                           AS vacancies,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY search_query), 1) AS vacancies_pct,
    COUNT(salary)                                                      AS with_salary,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary)::INT           AS salary_median
FROM v_vacancies
GROUP BY search_query, work_format_group
ORDER BY search_query, vacancies DESC;


-- 3. Топ навыков: в какой доле вакансий встречается и какое место занимает
CREATE VIEW mart_top_skills AS
WITH totals AS (
    SELECT search_query, COUNT(*) AS total_vacancies
    FROM v_vacancies
    GROUP BY search_query
),
skill_counts AS (
    SELECT
        v.search_query,
        s.name                                                         AS skill,
        COUNT(*)                                                       AS vacancies,
        COUNT(v.salary)                                                AS with_salary,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY v.salary)::INT     AS salary_median
    FROM v_vacancies v
    JOIN vacancy_skills vs ON vs.vacancy_id = v.id
    JOIN skills s ON s.id = vs.skill_id
    GROUP BY v.search_query, s.name
)
SELECT
    RANK() OVER (PARTITION BY c.search_query ORDER BY c.vacancies DESC) AS skill_rank,
    c.search_query,
    c.skill,
    c.vacancies,
    ROUND(100.0 * c.vacancies / t.total_vacancies, 1)                 AS vacancies_pct,
    c.with_salary,
    c.salary_median
FROM skill_counts c
JOIN totals t USING (search_query)
ORDER BY c.search_query, skill_rank, c.skill;


-- 4. Надбавка за навык: медиана зарплаты вакансий с навыком против медианы по запросу.
--    Только навыки, у которых не меньше 5 вакансий с зарплатой, иначе медиана случайна.
CREATE VIEW mart_skill_salary_premium AS
WITH overall AS (
    SELECT search_query, PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary) AS median_all
    FROM v_vacancies
    WHERE salary IS NOT NULL
    GROUP BY search_query
),
by_skill AS (
    SELECT
        v.search_query,
        s.name                                                         AS skill,
        COUNT(*)                                                       AS with_salary,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY v.salary)          AS median_skill
    FROM v_vacancies v
    JOIN vacancy_skills vs ON vs.vacancy_id = v.id
    JOIN skills s ON s.id = vs.skill_id
    WHERE v.salary IS NOT NULL
    GROUP BY v.search_query, s.name
    HAVING COUNT(*) >= 5
)
SELECT
    b.search_query,
    b.skill,
    b.with_salary,
    b.median_skill::INT                                                AS salary_median_with_skill,
    o.median_all::INT                                                  AS salary_median_all,
    ROUND((100.0 * (b.median_skill - o.median_all) / NULLIF(o.median_all, 0))::NUMERIC, 1) AS premium_pct
FROM by_skill b
JOIN overall o USING (search_query)
ORDER BY b.search_query, premium_pct DESC;


-- 5. Вакансии для начинающих: доля «без опыта» и их зарплата
CREATE VIEW mart_entry_level AS
SELECT
    search_query,
    COUNT(*)                                                           AS vacancies,
    COUNT(*) FILTER (WHERE experience = 'не требуется')                AS no_experience,
    ROUND(100.0 * COUNT(*) FILTER (WHERE experience = 'не требуется') / COUNT(*), 1) AS no_experience_pct,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary)
        FILTER (WHERE experience = 'не требуется')::INT                AS no_experience_salary_median,
    COUNT(*) FILTER (WHERE experience = 'не требуется' AND work_format_group = 'можно удалённо') AS no_experience_remote
FROM v_vacancies
GROUP BY search_query
ORDER BY search_query;


-- 6. Динамика публикаций по дням: скользящее среднее за 7 дней и накопительный итог
CREATE VIEW mart_daily_publications AS
WITH daily AS (
    SELECT search_query, published_date, COUNT(*) AS vacancies
    FROM v_vacancies
    WHERE published_date IS NOT NULL
    GROUP BY search_query, published_date
), date_bounds AS (
    SELECT search_query, MIN(published_date) AS first_day, MAX(published_date) AS last_day
    FROM daily
    GROUP BY search_query
), calendar AS (
    SELECT b.search_query, (b.first_day + d.day_offset) AS published_date
    FROM date_bounds b
    CROSS JOIN LATERAL generate_series(0, b.last_day - b.first_day) AS d(day_offset)
)
SELECT
    c.search_query,
    c.published_date,
    COALESCE(d.vacancies, 0) AS vacancies,
    ROUND(AVG(COALESCE(d.vacancies, 0)) OVER (
        PARTITION BY c.search_query ORDER BY c.published_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 1)                                                              AS vacancies_avg_7d,
    SUM(COALESCE(d.vacancies, 0)) OVER (
        PARTITION BY c.search_query ORDER BY c.published_date
    ) AS vacancies_cumulative
FROM calendar c
LEFT JOIN daily d USING (search_query, published_date)
ORDER BY c.search_query, c.published_date;


-- 7. Работодатели с наибольшим числом вакансий
CREATE VIEW mart_top_employers AS
SELECT
    DENSE_RANK() OVER (PARTITION BY search_query ORDER BY COUNT(*) DESC) AS employer_rank,
    search_query,
    employer,
    COUNT(*)                                                           AS vacancies,
    COUNT(*) FILTER (WHERE experience = 'не требуется')                AS no_experience,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary)::INT           AS salary_median
FROM v_vacancies
WHERE employer IS NOT NULL
GROUP BY search_query, employer
ORDER BY search_query, employer_rank, employer;
