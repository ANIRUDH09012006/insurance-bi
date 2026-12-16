CREATE INDEX stg_b_key ON stg_b(ben,year);
CREATE INDEX stg_c_key ON stg_c(type,claim,segment);
INSERT INTO issues SELECT 'beneficiary',id,'required_missing','completeness','error'
FROM stg_b WHERE ben='' OR year IS NULL;
INSERT INTO issues SELECT 'claim',id,'required_missing','completeness','error'
FROM stg_c WHERE ben='' OR raw_start='' OR raw_end='' OR raw_payment='' OR claim='' OR segment='';
INSERT INTO issues SELECT 'beneficiary',id,'invalid_beneficiary_key','validity','error'
FROM stg_b WHERE ben<>'' AND (length(ben)<>16 OR ben GLOB '*[^0-9A-F]*');
INSERT INTO issues SELECT 'beneficiary',id,'invalid_optional_values','validity','warning'
FROM stg_b WHERE raw_birth<>'' AND birth IS NULL OR raw_part_a<>'' AND part_a IS NULL
 OR raw_part_b<>'' AND part_b IS NULL;
INSERT INTO issues SELECT 'claim',id,'malformed_required','validity','error' FROM stg_c
WHERE raw_start<>'' AND start IS NULL OR raw_end<>'' AND end IS NULL
 OR raw_payment<>'' AND cents IS NULL OR ben<>'' AND (length(ben)<>16 OR ben GLOB '*[^0-9A-F]*')
 OR claim<>'' AND claim GLOB '*[^0-9]*' OR segment<>'' AND segment GLOB '*[^0-9]*'
 OR year IS NOT NULL AND year NOT BETWEEN 2008 AND 2010;
CREATE TEMP TABLE b_dups AS
SELECT ben,year,MIN(id) first_id,COUNT(*) n,MIN(payload)<>MAX(payload) conflict FROM stg_b
WHERE ben<>'' AND year IS NOT NULL GROUP BY ben,year HAVING COUNT(*)>1;
CREATE TEMP TABLE c_dups AS
SELECT type,claim,segment,MIN(id) first_id,COUNT(*) n,MIN(payload)<>MAX(payload) conflict FROM stg_c
WHERE claim<>'' AND segment<>'' GROUP BY type,claim,segment HAVING COUNT(*)>1;
INSERT INTO issues SELECT 'beneficiary',b.id,CASE WHEN g.conflict THEN 'duplicate_conflict' ELSE 'duplicate_surplus' END,
'uniqueness','error' FROM stg_b b JOIN b_dups g USING(ben,year) WHERE g.conflict OR b.id<>g.first_id;
INSERT INTO issues SELECT 'claim',c.id,CASE WHEN g.conflict THEN 'duplicate_conflict' ELSE 'duplicate_surplus' END,
'uniqueness','error' FROM stg_c c JOIN c_dups g USING(type,claim,segment) WHERE g.conflict OR c.id<>g.first_id;
INSERT INTO dim SELECT ben,year,load_id,id,birth,sex,state,part_a,part_b FROM stg_b b
WHERE NOT EXISTS(SELECT 1 FROM issues WHERE kind='beneficiary' AND row_id=b.id AND severity='error');
INSERT INTO issues SELECT 'claim',id,'end_before_start','consistency','error'
 FROM stg_c WHERE end<start;
INSERT INTO issues SELECT 'claim',c.id,'birth_after_claim','consistency','error'
 FROM stg_c c JOIN dim d USING(ben,year) WHERE c.start IS NOT NULL AND c.end IS NOT NULL AND d.birth>c.end;
INSERT INTO issues SELECT 'claim',c.id,'age_over_120','consistency','warning'
 FROM stg_c c JOIN dim d USING(ben,year)
 WHERE c.start IS NOT NULL AND c.end IS NOT NULL AND CAST(substr(c.start,1,4) AS INTEGER)-CAST(substr(d.birth,1,4) AS INTEGER)
       -(substr(c.start,6)<substr(d.birth,6))>120;
INSERT INTO issues SELECT 'claim',c.id,'orphan_beneficiary_year','referential_integrity','error'
 FROM stg_c c LEFT JOIN dim d USING(ben,year) WHERE c.ben<>'' AND c.year BETWEEN 2008 AND 2010 AND d.ben IS NULL;
INSERT INTO issues SELECT 'claim',id,'negative_adjustment','payment_monitoring','info'
 FROM stg_c WHERE cents<0;
INSERT INTO fact SELECT type,claim,segment,ben,year,start,end,cents,provider,dx,load_id,id
FROM stg_c c WHERE NOT EXISTS(SELECT 1 FROM issues WHERE kind='claim' AND row_id=c.id AND severity='error');
