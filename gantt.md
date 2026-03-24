```mermaid
gantt
    title Sensium AI — Client Delivery Timeline
    dateFormat YYYY-MM-DD

    section UNIVAR — Truck Building Optimizer [P0]
    Requirements            :u_tbo_req, 2026-03-26, 21d
    %% comment:u_tbo_req: This is a test
    Prototype               :u_tbo_proto, 2026-04-06, 21d
    Design                  :u_tbo_design, 2026-04-20, 14d
    Production              :u_tbo_prod, 2026-05-04, 28d
    section UNIVAR — Tiered Pricing Optimizer [P0]
    Requirements            :u_tpo_req, 2026-03-23, 21d
    Prototype               :u_tpo_proto, 2026-04-06, 22d
    Design                  :u_tpo_design, 2026-04-20, 14d
    Production              :u_tpo_prod, 2026-05-04, 28d
    section UNIVAR — LTL Freight Consolidation [P0]
    Requirements            :u_ltl_req, 2026-04-06, 21d
    Prototype               :u_ltl_proto, 2026-04-20, 21d
    Design                  :u_ltl_design, 2026-05-04, 14d
    Production              :u_ltl_prod, 2026-05-18, 28d
    section UNIVAR — OTIF Optimizer [P1]
    Requirements            :u_otif_req, 2026-03-23, 14d
    Prototype               :u_otif_proto, 2026-03-23, 14d
    Design                  :u_otif_design, 2026-03-23, 14d
    Production              :u_otif_prod, 2026-03-23, 70d
    section UNIVAR — Demand Forecaster [P1]
    Requirements            :u_df_req, 2026-03-23, 14d
    Prototype               :u_df_proto, 2026-03-23, 14d
    Design                  :u_df_design, 2026-03-23, 14d
    Production              :u_df_prod, 2026-03-23, 14d
    section UNIVAR — Inventory Health [P1]
    Requirements            :u_ih_req, 2026-03-23, 14d
    Prototype               :u_ih_proto, 2026-03-23, 14d
    Design                  :u_ih_design, 2026-04-06, 14d
    Production              :u_ih_prod, 2026-04-20, 28d
    section UNIVAR — Supplier Scorecards [P2]
    Requirements            :u_ss_req, 2026-03-23, 14d
    Prototype               :u_ss_proto, 2026-03-23, 14d
    Design                  :u_ss_design, 2026-03-23, 21d
    Production              :u_ss_prod, 2026-04-06, 28d
    section UNIVAR — Dashboard [P2]
    Requirements            :u_db_req, 2026-03-23, 14d
    Prototype               :u_db_proto, 2026-03-23, 14d
    Design                  :u_db_design, 2026-03-23, 14d
    Production              :u_db_prod, 2026-03-23, 14d
    section UNIVAR — Recommendations [P2]
    Requirements            :u_rec_req, 2026-03-23, 14d
    Prototype               :u_rec_proto, 2026-03-23, 14d
    Design                  :u_rec_design, 2026-04-06, 14d
    Production              :u_rec_prod, 2026-05-04, 28d
    section UNIVAR — What-If Simulation [P2]
    Requirements            :u_wis_req, 2026-03-23, 14d
    Prototype               :u_wis_proto, 2026-03-23, 14d
    Design                  :u_wis_design, 2026-03-23, 14d
    Production              :u_wis_prod, 2026-03-23, 14d
    section VERTIV — Supplier Scorecards
    Requirements            :v_ss_req, 2026-04-20, 28d
    Prototype               :v_ss_proto, 2026-05-18, 14d
    Design                  :v_ss_design, 2026-06-01, 14d
    Production              :v_ss_prod, 2026-06-15, 28d
    section VERTIV — Purchasing / TCO
    Requirements            :v_tco_req, 2026-05-04, 28d
    Prototype               :v_tco_proto, 2026-06-01, 14d
    Design                  :v_tco_design, 2026-06-15, 14d
    Production              :v_tco_prod, 2026-06-29, 14d
    section VERTIV — OTIF Optimizer (Mfg)
    Requirements            :v_otif_req, 2026-05-18, 28d
    Prototype               :v_otif_proto, 2026-06-15, 14d
    Design                  :v_otif_design, 2026-06-29, 14d
    Production              :v_otif_prod, 2026-06-29, 14d
    section DNOW — Demand Forecaster
    Requirements            :d_df_req, 2026-04-20, 28d
    Prototype               :d_df_proto, 2026-05-18, 14d
    Design                  :d_df_design, 2026-06-01, 14d
    Production              :d_df_prod, 2026-06-15, 28d
    section DNOW — Inventory Health (VMI)
    Requirements            :d_ih_req, 2026-05-04, 28d
    Prototype               :d_ih_proto, 2026-06-01, 14d
    Design                  :d_ih_design, 2026-06-15, 14d
    Production              :d_ih_prod, 2026-06-29, 14d
    section DNOW — OTIF Optimizer (Hub-Spoke)
    Requirements            :d_otif_req, 2026-05-18, 28d
    Prototype               :d_otif_proto, 2026-06-15, 14d
    Design                  :d_otif_design, 2026-06-29, 14d
    Production              :d_otif_prod, 2026-06-29, 14d
```
