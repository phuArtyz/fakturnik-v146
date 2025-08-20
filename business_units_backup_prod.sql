PRAGMA foreign_keys=OFF;
BEGIN TRANSACTION;
CREATE TABLE business_units (
                id TEXT PRIMARY KEY, -- UUID from JSON
                agent_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                nip TEXT DEFAULT '',
                csv_id TEXT UNIQUE NOT NULL,
                location_name TEXT,
                room_count REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, location_id INTEGER, ulica TEXT DEFAULT "", kod_pocztowy TEXT DEFAULT "", miasto TEXT DEFAULT "", deleted_at TIMESTAMP DEFAULT NULL,
                FOREIGN KEY (agent_id) REFERENCES agents (id) ON DELETE CASCADE,
                FOREIGN KEY (location_name) REFERENCES locations (name) ON UPDATE CASCADE
            );
INSERT INTO business_units VALUES('96810f66-0930-4724-aa85-c9597e1560a6',102,'Szkoła Muzyki Magdalena Dylus','9542723544','23','Katowice, Czerwińskiego 6',5.0,'2025-08-10 22:08:51','2025-08-18 08:43:21',81,'Czerwińskiego 6','40-123 ','Katowice',NULL);
INSERT INTO business_units VALUES('668530af-5838-4546-993d-38290c863a8b',103,'Artyz Łódź Kosik Sp. z o.o.','','12','Łódź (Wieniawskiego + Krzemieniecka)',9.0,'2025-08-10 22:08:51','2025-08-10 22:08:51',83,'','','',NULL);
INSERT INTO business_units VALUES('1de75420-428a-4f8d-be54-edd5d26c1e70',104,'Artyz Poznań Starosta Sp. z o.o.','','11','Langiewicza 23, 61-502 Poznań',1.75,'2025-08-10 22:08:51','2025-08-10 22:08:51',85,'','','',NULL);
INSERT INTO business_units VALUES('cc076efa-9363-4291-b17f-a89ba3809e16',105,'Artyz Poznań Starosta Sp. z o.o.','','30','Langiewicza 23, 61-502 Poznań',1.75,'2025-08-10 22:08:51','2025-08-10 22:08:51',85,'','','','2025-08-20 17:40:13');
INSERT INTO business_units VALUES('1e898821-62cc-4628-aa12-970abbbaa8ec',106,'Artyz Poznań Wrotyńska Sp. z o.o.','','20','Langiewicza 23, 61-502 Poznań',3.5,'2025-08-10 22:08:51','2025-08-10 22:08:51',85,'','','',NULL);
INSERT INTO business_units VALUES('8d39c217-422f-4ce4-8f93-45c588490f02',107,'Artyz Poznań Kijek Sp. z o.o.','','18','Piękna 51, 60-589 Poznań',3.0,'2025-08-10 22:08:51','2025-08-10 22:08:51',86,'','','',NULL);
INSERT INTO business_units VALUES('2935c318-196b-4d5e-870e-f2589fd4e42e',108,'Artyz Poznań Gargała Sp. z o.o.','','6','Serbska 11, 61-696 Poznań',7.0,'2025-08-10 22:08:51','2025-08-10 22:08:51',87,'','','',NULL);
INSERT INTO business_units VALUES('e00393fa-687d-47e2-a4e6-27a9797a7094',109,'Artyz Szczecin Kwiecień 1 Sp. z o.o.','','15','Felczaka 20, 71-417 Szczecin',1.5,'2025-08-10 22:08:51','2025-08-10 22:08:51',88,'','','',NULL);
INSERT INTO business_units VALUES('e3504ec0-09cc-48dc-9a71-cac1ed761703',109,'Artyz Szczecin Kwiecień 2 Sp. z o.o.','','29','Felczaka 20, 71-417 Szczecin',1.5,'2025-08-10 22:08:51','2025-08-10 22:08:51',88,'','','',NULL);
INSERT INTO business_units VALUES('59575f2c-78c1-4358-8265-10b5d29f505c',110,'Artyz Szczecin Opiela 1 Sp. z o.o.','','8','Miodowa 191, 71-497 Szczecin',2.5,'2025-08-10 22:08:51','2025-08-10 22:08:51',89,'','','',NULL);
INSERT INTO business_units VALUES('ce9c02bb-bf92-475a-bfde-26608bcf0863',110,'Artyz Szczecin Opiela 2 Sp. z o.o.','','9','Miodowa 191, 71-497 Szczecin',2.5,'2025-08-10 22:08:51','2025-08-10 22:08:51',89,'','','',NULL);
INSERT INTO business_units VALUES('0aa667d7-cf44-4203-ab48-bded2be3d052',111,'Artyz Szczecin Porczak Sp. z o.o.','','24','Mieszka I 62, 71-011 Szczecin',4.25,'2025-08-10 22:08:51','2025-08-10 22:08:51',90,'','','',NULL);
INSERT INTO business_units VALUES('22c7519c-8a33-4442-a46f-d48894bc1a42',112,'Artyz Szczecin Bury Sp. z o.o.','','14','Mieszka I 62, 71-011 Szczecin',3.25,'2025-08-10 22:08:51','2025-08-10 22:08:51',90,'','','',NULL);
INSERT INTO business_units VALUES('f8e32c9a-f623-478a-9aa5-4acfd269def4',113,'Artyz Szczecin Łozińska Sp. z o.o.','','1','Mieszka I 62, 71-011 Szczecin',3.25,'2025-08-10 22:08:51','2025-08-10 22:08:51',90,'','','',NULL);
INSERT INTO business_units VALUES('2381bbc2-4f92-48c0-8f4d-547104ce7d61',114,'Artyz Szczecin Sikora Sp. z o.o.','','5','Mieszka I 62, 71-011 Szczecin',3.25,'2025-08-10 22:08:51','2025-08-10 22:08:51',90,'','','','2025-08-20 17:37:10');
INSERT INTO business_units VALUES('047a7d3c-82d7-44d6-832f-df05cdf553ca',115,'Artyz Szczecin Podgórska - Baran Sp. z o.o.','','16','Wierzyńskiego 7a , 70-786 Szczecin',3.0,'2025-08-10 22:08:51','2025-08-10 22:08:51',16,'','','',NULL);
INSERT INTO business_units VALUES('371ff12a-e4e8-486d-8932-19078ec3bed8',116,'Artyz Warszawa Głogowski Sp. z o.o.','','2','Tarnowiecka 13, 04-133 Warszawa',7.0,'2025-08-10 22:08:51','2025-08-10 22:08:51',92,'','','','2025-08-20 17:40:01');
INSERT INTO business_units VALUES('40a0b6f5-6719-4080-bb18-d170333ed0a7',117,'Szkoła Muzyki Julia Anuszewska','5214084534','27','Warszawa, Bacha 2',12.0,'2025-08-10 22:08:51','2025-08-19 08:07:06',93,'Bacha 2','02-743','Warszawa',NULL);
INSERT INTO business_units VALUES('e770e5cb-e65e-43df-b8c3-63ac6cf2e1f0',118,'Artyz Legionowo Pankowska vel Jankowska Sp. z o.o.','','26','Kościuszki 114, 05-120 Legionowo',4.0,'2025-08-10 22:08:51','2025-08-10 22:08:51',94,'','','',NULL);
INSERT INTO business_units VALUES('f64a75bf-bbc8-4413-a365-2708f0080a82',119,'Artyz Kraków Kosek-Giłka Sp. z o.o.','','28','Pachońskiego 9, 31-223 Kraków',7.0,'2025-08-10 22:08:51','2025-08-10 22:08:51',95,'','','',NULL);
INSERT INTO business_units VALUES('75ba4d75-1a28-4b39-a91b-9e692a6bcb2a',121,'Liam Lech Furdyna Piano Studio','','AUTO_121','Warszawa, Tarnowiecka 13',1.0,'2025-08-17T14:40:52.207475','2025-08-17 14:40:52',NULL,'','','',NULL);
INSERT INTO business_units VALUES('eee5097f-73ad-4655-8438-a4ff3035632c',122,'Szkoła Muzyki Gabriela Kalinowska','','AUTO_122','Zabrze, Wolności 197',2.0,'2025-08-17T14:40:52.213103','2025-08-17 14:40:52',NULL,'','','',NULL);
INSERT INTO business_units VALUES('e020c09b-9484-4f80-923f-c332f4519c4f',123,'Szkoła Muzyki Julia Chętka','','AUTO_123','Gdańsk, Chrobrego 76',3.0,'2025-08-17T14:40:52.219883','2025-08-17 14:40:52',NULL,'','','',NULL);
INSERT INTO business_units VALUES('ea5d7a32-cbd8-46a9-88ad-df0cb14a3d91',124,'Szkoła Muzyki Wioletta Liber','','AUTO_124','Kraków, Os. Złotej Jesieni 7',4.0,'2025-08-17T14:40:52.226651','2025-08-17 14:40:52',NULL,'','','',NULL);
INSERT INTO business_units VALUES('f1d063d5-c260-4f08-b181-f74da38a524b',125,'Szkoła Muzyki Adam Pęczyński','','19','Bydgoszcz, Huzarska 6a',2.0,'2025-08-20 17:45:44','2025-08-20 17:45:44',NULL,'','','',NULL);
INSERT INTO business_units VALUES('c3b67810-1f7e-4963-9914-afb7b78f5292',125,'Szkoła Muzyki Adam Pęczyński','','38','Bydgoszcz, Fordońska 199',7.0,'2025-08-20 17:45:44','2025-08-20 17:45:44',NULL,'','','',NULL);
COMMIT;
