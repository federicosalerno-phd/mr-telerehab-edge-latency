# CSV columns (auto-generated)

Generated from the files under `data/` by the repository build script. Column names are the original (Italian) ones written by the measurement software; see [data_dictionary.md](data_dictionary.md) for their meaning.

## `controllo_orologi.csv`

1 files, in: clock_check

`prova`, `cartella`, `fine_pc`, `ping_totali`, `ping_veloci`, `ping_impossibili`, `scarto_ms`, `incertezza_ms`, `scarto_inizio_ms`, `scarto_fine_ms`, `deriva_us_s`, `salti`, `pc_server_diretto_mediana_ms`, `pc_server_diretto_p95_ms`, `server_pc_mano_diretto_mediana_ms`, `server_pc_mano_diretto_p95_ms`, `server_pc_giudizio_diretto_mediana_ms`, `pc_server_corretto_mediana_ms`, `server_pc_mano_corretto_mediana_ms`, `server_pc_giudizio_corretto_mediana_ms`, `meta_giro_mano_mediana_ms`, `giudizio`

## `gateway_frame.csv`

106 files, in: gateway_analysis

`frame_id`, `t1_ns`, `t2_ns`, `t3_ns`, `t4_ns`, `t5_ns`, `t7_ns`, `t9_ns`, `t11_ns`, `t2_primo_ns`, `t3_primo_ns`, `byte_frame`, `ripetuti_lato_paziente`, `ripetuti_lato_server`, `durata_passaggio_us`, `gateway_andata_us`, `server_us`, `gateway_ritorno_us`, `rete_lato_paziente_us`, `rete_lato_server_us`, `totale_us`, `tratto_pc_gateway_us`, `tratto_gateway_server_us`, `tratto_server_gateway_us`, `tratto_gateway_pc_us`

## `gateway_giudizi.csv`

106 files, in: gateway_analysis

`frame_id`, `t1_ns`, `t2_ns`, `t3_ns`, `t4_ns`, `t6_ns`, `t8_ns`, `t10_ns`, `t12_ns`, `gateway_andata_us`, `server_us`, `gateway_ritorno_us`, `rete_lato_paziente_us`, `rete_lato_server_us`, `totale_us`, `tratto_pc_gateway_us`, `tratto_gateway_server_us`, `tratto_server_gateway_us`, `tratto_gateway_pc_us`

## `gateway_messaggi.csv`

106 files, in: gateway_analysis

`tipo`, `frame_id`, `orario_ns`, `verso`, `entrata_primo_ns`, `entrata_ns`, `uscita_primo_ns`, `uscita_ns`, `attraversamento_us`, `byte`, `ripetuti_entrata`, `ripetuti_uscita`, `visto_entrata`, `visto_uscita`

## `gateway_ping.csv`

106 files, in: gateway_analysis

`seq`, `t_a_ns`, `g1_ns`, `g2_ns`, `t_b_ns`, `t_c_ns`, `g3_ns`, `g4_ns`, `t_d_ns`, `gateway_andata_us`, `gateway_ritorno_us`, `giro_lato_paziente_us`, `scarto_gateway_pc_us`, `giro_lato_server_us`, `scarto_server_gateway_us`

## `paziente_frame.csv`

145 files, in: patient_pc

`frame_id`, `t_cattura_ns`, `t_pronta_ns`, `t1_ns`, `jpeg_byte`, `compressione_us`, `attesa_invio_us`

## `paziente_messaggi.csv`

145 files, in: patient_pc

`tipo`, `frame_id`, `t1_ns`, `t4_ns`, `t_server_ns`, `t_arrivo_ns`, `t_inoltro_ns`, `totale_us`, `server_us`, `rete_us`, `inoltro_us`, `mano_presente`, `esercizio`, `gesto`, `esito`, `confidenza`

## `paziente_ping.csv`

145 files, in: patient_pc

`seq`, `t_a_ns`, `t_b_ns`, `t_c_ns`, `t_d_ns`, `rtt_us`, `scarto_us`

## `paziente_ricevute.csv`

145 files, in: patient_pc

`tipo`, `frame_id`, `t1_ns`, `t_inoltro_ns`, `t_ricevuta_ns`, `t_arrivo_visore_ns`, `t_mostrato_visore_ns`, `t_invio_visore_ns`, `giro_us`, `dentro_visore_us`, `rete_visore_us`, `mostrato_us`, `stima_arrivo_us`, `stima_mostrato_us`

## `ponte_srt.csv`

133 files, in: srt_bridge_client, srt_bridge_server

`t_s`, `ora`, `pacchetti_inviati`, `pacchetti_ricevuti`, `persi_visti_da_chi_invia`, `persi_visti_da_chi_riceve`, `ritrasmessi`, `nak_inviati`, `nak_ricevuti`, `buttati_in_invio_troppo_tardi`, `buttati_in_ricezione_troppo_tardi`, `rtt_ms`, `latenza_ricezione_ms`, `latenza_invio_ms`, `fec_recuperati`, `fec_non_recuperabili`, `fec_pacchetti_extra`, `buffer_ricezione_ms`, `buffer_invio_ms`, `byte_da_tcp`, `byte_da_srt`

## `riepilogo_prove.csv`

2 files, in: gateway_analysis

`prova`, `scenario`, `valida`, `esclusione`, `catture`, `paziente`, `risultati`, `fine_pc`, `frame_inviati`, `fps_invio`, `frame_abbinati`, `giudizi_abbinati`, `ricevute_mano`, `ricevute_giudizio`, `persi_lato_paziente`, `persi_lato_server`, `regole_di_rete`, `file_mancanti`, `avvisi`, `totale_mano_mediana_ms`, `totale_mano_p95_ms`, `totale_giudizio_mediana_ms`, `totale_giudizio_p95_ms`, `rete_lato_paziente_mediana_ms`, `rete_lato_paziente_p95_ms`, `gateway_andata_mediana_ms`, `gateway_andata_p95_ms`, `rete_lato_server_mediana_ms`, `rete_lato_server_p95_ms`, `server_mano_mediana_ms`, `server_mano_p95_ms`, `server_giudizio_mediana_ms`, `server_giudizio_p95_ms`, `gateway_ritorno_mano_mediana_ms`, `gateway_ritorno_mano_p95_ms`, `gateway_ritorno_giudizio_mediana_ms`, `gateway_ritorno_giudizio_p95_ms`, `visore_rete_mediana_ms`, `visore_rete_p95_ms`, `mano_nel_visore_mediana_ms`, `mano_nel_visore_p95_ms`, `mano_applicata_mediana_ms`, `mano_applicata_p95_ms`, `jitter_pc_gateway_medio_ms`, `jitter_pc_gateway_p95_ms`, `jitter_gateway_andata_medio_ms`, `jitter_gateway_andata_p95_ms`, `jitter_gateway_server_medio_ms`, `jitter_gateway_server_p95_ms`, `jitter_server_mano_medio_ms`, `jitter_server_mano_p95_ms`, `jitter_server_gateway_medio_ms`, `jitter_server_gateway_p95_ms`, `jitter_gateway_ritorno_mano_medio_ms`, `jitter_gateway_ritorno_mano_p95_ms`, `jitter_gateway_pc_medio_ms`, `jitter_gateway_pc_p95_ms`, `jitter_totale_mano_medio_ms`, `jitter_totale_mano_p95_ms`, `jitter_totale_giudizio_medio_ms`, `jitter_totale_giudizio_p95_ms`

## `riepilogo_scenari.csv`

2 files, in: gateway_analysis

`scenario`, `prove_totali`, `prove_valide`, `prove_usate`, `regole_di_rete`, `totale_mano_n`, `totale_mano_mediana_ms`, `totale_mano_p95_ms`, `totale_mano_massimo_ms`, `totale_mano_mediana_min_ms`, `totale_mano_mediana_max_ms`, `totale_giudizio_n`, `totale_giudizio_mediana_ms`, `totale_giudizio_p95_ms`, `totale_giudizio_massimo_ms`, `totale_giudizio_mediana_min_ms`, `totale_giudizio_mediana_max_ms`, `rete_lato_paziente_n`, `rete_lato_paziente_mediana_ms`, `rete_lato_paziente_p95_ms`, `rete_lato_paziente_massimo_ms`, `rete_lato_paziente_mediana_min_ms`, `rete_lato_paziente_mediana_max_ms`, `gateway_andata_n`, `gateway_andata_mediana_ms`, `gateway_andata_p95_ms`, `gateway_andata_massimo_ms`, `gateway_andata_mediana_min_ms`, `gateway_andata_mediana_max_ms`, `rete_lato_server_n`, `rete_lato_server_mediana_ms`, `rete_lato_server_p95_ms`, `rete_lato_server_massimo_ms`, `rete_lato_server_mediana_min_ms`, `rete_lato_server_mediana_max_ms`, `server_mano_n`, `server_mano_mediana_ms`, `server_mano_p95_ms`, `server_mano_massimo_ms`, `server_mano_mediana_min_ms`, `server_mano_mediana_max_ms`, `server_giudizio_n`, `server_giudizio_mediana_ms`, `server_giudizio_p95_ms`, `server_giudizio_massimo_ms`, `server_giudizio_mediana_min_ms`, `server_giudizio_mediana_max_ms`, `gateway_ritorno_mano_n`, `gateway_ritorno_mano_mediana_ms`, `gateway_ritorno_mano_p95_ms`, `gateway_ritorno_mano_massimo_ms`, `gateway_ritorno_mano_mediana_min_ms`, `gateway_ritorno_mano_mediana_max_ms`, `gateway_ritorno_giudizio_n`, `gateway_ritorno_giudizio_mediana_ms`, `gateway_ritorno_giudizio_p95_ms`, `gateway_ritorno_giudizio_massimo_ms`, `gateway_ritorno_giudizio_mediana_min_ms`, `gateway_ritorno_giudizio_mediana_max_ms`, `visore_rete_n`, `visore_rete_mediana_ms`, `visore_rete_p95_ms`, `visore_rete_massimo_ms`, `visore_rete_mediana_min_ms`, `visore_rete_mediana_max_ms`, `mano_nel_visore_n`, `mano_nel_visore_mediana_ms`, `mano_nel_visore_p95_ms`, `mano_nel_visore_massimo_ms`, `mano_nel_visore_mediana_min_ms`, `mano_nel_visore_mediana_max_ms`, `mano_applicata_n`, `mano_applicata_mediana_ms`, `mano_applicata_p95_ms`, `mano_applicata_massimo_ms`, `mano_applicata_mediana_min_ms`, `mano_applicata_mediana_max_ms`, `jitter_pc_gateway_coppie`, `jitter_pc_gateway_medio_ms`, `jitter_pc_gateway_p95_ms`, `jitter_gateway_andata_coppie`, `jitter_gateway_andata_medio_ms`, `jitter_gateway_andata_p95_ms`, `jitter_gateway_server_coppie`, `jitter_gateway_server_medio_ms`, `jitter_gateway_server_p95_ms`, `jitter_server_mano_coppie`, `jitter_server_mano_medio_ms`, `jitter_server_mano_p95_ms`, `jitter_server_gateway_coppie`, `jitter_server_gateway_medio_ms`, `jitter_server_gateway_p95_ms`, `jitter_gateway_ritorno_mano_coppie`, `jitter_gateway_ritorno_mano_medio_ms`, `jitter_gateway_ritorno_mano_p95_ms`, `jitter_gateway_pc_coppie`, `jitter_gateway_pc_medio_ms`, `jitter_gateway_pc_p95_ms`, `jitter_totale_mano_coppie`, `jitter_totale_mano_medio_ms`, `jitter_totale_mano_p95_ms`, `jitter_totale_giudizio_coppie`, `jitter_totale_giudizio_medio_ms`, `jitter_totale_giudizio_p95_ms`

## `server_frame.csv`

147 files, in: ai_server

`frame_id`, `t1_ns`, `t4_ns`, `inizio_ns`, `attesa_us`, `decodifica_us`, `mediapipe_us`, `scena_us`, `t5_ns`, `mano_presente`, `lato`, `punteggio_lato`, `lstm_avviata`

## `server_giudizi.csv`

147 files, in: ai_server

`frame_id`, `t1_ns`, `t4_ns`, `avvio_lstm_ns`, `lstm_us`, `t6_ns`, `esercizio`, `gesto`, `confidenza`, `esito`, `stabile`

## `tabella_risultati.csv`

3 files, in: gateway_analysis, summary

`scenario`, `pacchetto`, `tratta`, `numero_campioni`, `media_ms`, `mediana_ms`, `dev_std_ms`, `p95_ms`, `note`
