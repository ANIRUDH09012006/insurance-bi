PRAGMA foreign_keys = ON;
CREATE TABLE source_loads (
 id INTEGER PRIMARY KEY, type TEXT NOT NULL, year INTEGER, member TEXT NOT NULL,
 sha256 TEXT UNIQUE NOT NULL, compressed_bytes INTEGER NOT NULL, rows INTEGER NOT NULL
);
CREATE TABLE stg_b (
 id INTEGER PRIMARY KEY, load_id INTEGER REFERENCES source_loads, ben TEXT, year INTEGER,
 raw_birth TEXT, birth TEXT, sex TEXT, state TEXT, raw_part_a TEXT, raw_part_b TEXT,
 part_a INTEGER, part_b INTEGER, payload TEXT
);
CREATE TABLE stg_c (
 id INTEGER PRIMARY KEY, load_id INTEGER REFERENCES source_loads, type TEXT, claim TEXT,
 segment TEXT, ben TEXT, raw_start TEXT, raw_end TEXT, raw_payment TEXT,
 start TEXT, end TEXT, year INTEGER, cents INTEGER, provider TEXT, dx TEXT, payload TEXT
);
CREATE TABLE issues (
 kind TEXT NOT NULL, row_id INTEGER NOT NULL, rule TEXT NOT NULL, dimension TEXT NOT NULL,
 severity TEXT NOT NULL, PRIMARY KEY (kind,row_id,rule)
);
CREATE INDEX issues_dim ON issues (dimension,kind,row_id);
CREATE INDEX issues_severity ON issues(kind,row_id,severity);
CREATE TABLE dim (
 ben TEXT, year INTEGER, load_id INTEGER REFERENCES source_loads, src INTEGER UNIQUE REFERENCES stg_b,
 birth TEXT, sex TEXT, state TEXT, part_a INTEGER, part_b INTEGER,
 PRIMARY KEY (ben,year)
);
CREATE TABLE fact (
 type TEXT, claim TEXT, segment TEXT, ben TEXT, year INTEGER, start TEXT, end TEXT,
 cents INTEGER NOT NULL, provider TEXT, dx TEXT, load_id INTEGER REFERENCES source_loads,
 src INTEGER UNIQUE REFERENCES stg_c, PRIMARY KEY (type,claim,segment),
 FOREIGN KEY (ben,year) REFERENCES dim(ben,year)
);
CREATE INDEX fact_by_ben_year ON fact(ben,year);
CREATE INDEX fact_by_year_type ON fact(year,type);
CREATE INDEX fact_by_payment ON fact(type,cents);
CREATE VIEW enriched AS
SELECT f.*, d.sex, d.state,
  CAST(julianday(f.end)-julianday(f.start) AS INTEGER) duration_days,
  CAST(substr(f.start,1,4) AS INTEGER)-CAST(substr(d.birth,1,4) AS INTEGER)-
    (substr(f.start,6)<substr(d.birth,6)) age
FROM fact f JOIN dim d USING(ben,year);
