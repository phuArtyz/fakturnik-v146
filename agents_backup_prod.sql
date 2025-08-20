PRAGMA foreign_keys=OFF;
BEGIN TRANSACTION;
CREATE TABLE agents (
                id INTEGER PRIMARY KEY,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                city TEXT,
                active BOOLEAN DEFAULT 1,
                billing_mode TEXT DEFAULT 'separate',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
INSERT INTO agents VALUES(101,'Adam','Pęczyński TEST','adam@test.pl','Bydgoszcz',0,'separate','2025-08-10 22:08:51','2025-08-18 22:22:30');
INSERT INTO agents VALUES(102,'Magdalena','Dylus','magdalena.dylus@artyz.pl','Katowice',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(103,'Klaudia','Kosik','klaudia.kosik@artyz.pl','Łódź',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(104,'Katarzyna','Starosta','katarzyna.starosta@artyz.pl','Poznań',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(105,'Małgorzata','Starosta','małgorzata.starosta@artyz.pl','Poznań',0,'separate','2025-08-10 22:08:51','2025-08-20 17:40:13');
INSERT INTO agents VALUES(106,'Aleksandra','Wrotyńska','aleksandra.wrotynska@artyz.pl','Poznań',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(107,'Marta','Kijek','marta.kijek@artyz.pl','Poznań',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(108,'Marta','Gargała','marta.gargala@artyz.pl','Poznań',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(109,'Sara','Kwiecień','sara.kwiecien@artyz.pl','Szczecin',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(110,'Krzysztof','Opiela','kropla@szczecin.home.pl','Szczecin',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(111,'Agata','Porczak','agata.porczak@artyz.pl','Szczecin',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(112,'Weronika','Bury','weronika.bury@artyz.pl','Szczecin',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(113,'Aleksandra','Łozińska','aleksandra.lozinska@artyz.pl','Szczecin',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(114,'Piotr','Sikora','piotr.sikora@artyz.pl','Szczecin',0,'separate','2025-08-10 22:08:51','2025-08-20 17:37:10');
INSERT INTO agents VALUES(115,'Alicja','Podgórska - Baran','alicja.podgorska.baran@artyz.pl','Szczecin',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(116,'Mateusz','Głogowski','mateusz.glogowski@artyz.pl','Warszawa',0,'separate','2025-08-10 22:08:51','2025-08-20 17:40:01');
INSERT INTO agents VALUES(117,'Julia','Anuszewska','julia.anuszewska@artyz.pl','Warszawa',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(118,'Anna','Pankowska vel Jankowska','anna.pankowska@artyz.pl','Legionowo',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(119,'Zuzanna','Kosek-Giłka','zuzanna.kosek.gilka@artyz.pl','Kraków',1,'separate','2025-08-10 22:08:51','2025-08-10 22:08:51');
INSERT INTO agents VALUES(120,'Test','Agent','test.agent@artyz.pl','Testowo',0,'separate','2025-08-10 22:08:51','2025-08-17 22:16:18');
INSERT INTO agents VALUES(121,'Liam Lech','Furdyna','liam.furdyna@artyz.pl','Warszawa',1,'separate','2025-08-17T14:40:52.206484','2025-08-17 14:40:52');
INSERT INTO agents VALUES(122,'Gabriela','Kalinowska','gabriela.kalinowska@artyz.pl','Zabrze',1,'separate','2025-08-17T14:40:52.212190','2025-08-17 14:40:52');
INSERT INTO agents VALUES(123,'Julia','Chętka','julia.chetka@artyz.pl','Gdańsk',1,'separate','2025-08-17T14:40:52.218590','2025-08-17 14:40:52');
INSERT INTO agents VALUES(124,'Wioletta','Liber','wioletta.liber@artyz.pl','Kraków',1,'separate','2025-08-17T14:40:52.225436','2025-08-17 14:40:52');
INSERT INTO agents VALUES(125,'Adam','Pęczyński','adam.peczynski@artyz.pl','Bydgoszcz',1,'separate','2025-08-20 17:45:42','2025-08-20 17:45:42');
COMMIT;
