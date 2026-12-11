-- Dati inventati da caricare nello schema precedente alla migrazione.
INSERT INTO famiglie (id, referente_nome, referente_cognome, email)
VALUES (10, 'Anna', 'Esempio', 'esempio@example.org');
INSERT INTO partecipanti (id, famiglia_id, nome, cognome, prezzo_netto)
VALUES (20, 10, 'Anna', 'Esempio', 42);
INSERT INTO pagamenti (id, partecipante_id, importo_pagato) VALUES (30, 20, 12);
INSERT INTO tariffe (id, tipo_evento) VALUES (40, 'cun_fest');
INSERT INTO periodi_evento (id, tipo_evento, data_inizio, data_fine)
VALUES (50, 'cun_fest', '2026-08-01', '2026-08-02');
INSERT INTO ricevute_pagamento (id, famiglia_id, nome_file_originale, storage_path, drive_file_id)
VALUES (60, 10, 'file-inventato', 'percorso-inventato', 'riferimento-inventato');
INSERT INTO ricevuta_partecipanti (ricevuta_id, partecipante_id) VALUES (60, 20);
