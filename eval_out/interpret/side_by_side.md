# The Interpretation Agent with and without the Label-Free Anomaly Discovery Agent's sensor attribution

The same window, reference and metadata in both requests; only `contributing_channels` and the `anomaly` definition differ. **With:** the points od's attribution names (Stage 4). **Without:** Stage 3's robust-z points (`interpret.py` without the flag).

20 episodes; the points differ in 18.

## AHU1 #1 Tue Jun 11 10:00 — Dampers are closed during cooling regime (same points)

- **with** sent: fan_exahust_air/real, fan_fresh_air/real
- **without** sent: fan_exahust_air/real, fan_fresh_air/real

**With:** The system is operating in an **anomaly** state, characterized by the exhaust fan (logic__real_value__fan_exahust_air) running at a significantly lower rate of 0.08 compared to its usual 1.00, while the fresh-air fan (logic__real_value__fan_fresh_air) exhibits a standard deviation of 0.20, indicating it is swinging more than the typical 0.00. This deviation from the unit's normal six-month baseline suggests the exhaust fan is not engaging as expected, likely due to a control signal issue or a mechanical fault preventing it from reaching its required state, whereas the fresh-air fan's increased variability may indicate instability in the supply air management. To address this, the operator should inspect the exhaust fan's control signals and mechanical components to determine why it is failing to maintain its standard operational level.

**Without:** The system is operating in an **anomaly** state, characterized by the exhaust fan (logic__real_value__fan_exahust_air) running at a much lower average rate of 0.08 compared to its usual 1.00, with significantly more variability (standard deviation of 0.28 versus the usual 0.00). This erratic behavior is accompanied by the fresh-air fan (logic__real_value__fan_fresh_air) also showing increased variability (standard deviation of 0.20 versus the usual 0.00). These deviations from the unit's typical 2-hour operational patterns indicate a disruption in the expected fan cycling behavior. To address this, check the physical status and control signals of the exhaust and fresh-air fans to identify the cause of the reduced duty cycle and increased instability.

## AHU1 #2 Wed Jul 17 11:25 — Zone inlet temperature sensor indicates 150 °C

- **with** sent: supply_air_outlet/real
- **without** sent: supply_air_outlet/real, chiller_valve/cmd

**With:** The system is operating in an **anomaly** state, characterized by the supply air leaving the unit (air_temperature__real_value__supply_air_outlet) averaging 117.3 degC, which is significantly higher than the usual 21.1 degC baseline for this equipment. This extreme temperature suggests a potential issue with the heating logic or valve control, as the supply air is much hotter than expected during this 2-hour window. To investigate, check the signal__required_value__heater_valve to see if it is commanding excessive heat, or inspect the water_temperature__real_value__heater_behind to verify if the heating coil is overheating.

**Without:** The system is operating in an **anomaly** state, characterized by the supply air leaving the unit (air_temperature__real_value__supply_air_outlet) averaging 117.3 degC with a standard deviation of 54.7 degC, compared to the usual 21.1 degC and 0.81 degC respectively, while the cooling coil valve signal (signal__required_value__chiller_valve) swings with a standard deviation of 35.8% against a usual 0.00%. This indicates the unit is producing excessively hot and unstable supply air while the cooling valve is actively modulating, suggesting a failure in the cooling loop or a control logic error where the valve is not effectively reducing the temperature. Check the cooling coil valve actuator and the signal__required_value__chiller_valve command to ensure the valve is opening sufficiently to cool the air.

## AHU1 #3 Fri Mar 01 08:00 — Dampers are closed during heating regime

- **with** sent: fan_fresh_air/real, fan_exahust_air/real
- **without** sent: heater/cmd, fan_exahust_air/real, fan_fresh_air/real

**With:** The system is in an **anomaly** state, characterized by the fresh-air and exhaust fans running at a significantly lower rate than their usual operational baseline. This deviation is evidenced by the **supply (fresh-air) fan logic (logic__real_value__fan_fresh_air)** averaging 0.08 (0/1) and the **exhaust fan logic (logic__real_value__fan_exahust_air)** averaging 0.08 (0/1), compared to the unit's typical performance of 1.00 for both channels. These logic signals control the physical operation of the fans, indicating a substantial reduction in airflow capacity relative to standard conditions. To address this, verify the fan power supply and control signals to determine why the fans are not engaging at their usual frequency.

**Without:** The system is operating in an **anomaly** state, characterized by the heating water temperature set point swinging with a standard deviation of 14.3 degC compared to the usual 0.00 degC, while the exhaust fan (logic__real_value__fan_exahust_air) and fresh-air fan (logic__real_value__fan_fresh_air) are running at only 0.08 on average instead of the usual 1.00. This indicates a significant deviation from the unit's typical 2-hour operational baseline over the last six months, specifically affecting the heating control logic and fan status during the 08:00 to 09:55 window. To address this, verify the stability of the heating water temperature set point and check for any recent changes in the controller logic or sensor calibration.

## AHU1 #4 Fri May 03 05:20 — no labelled fault

- **with** sent: exahust_air_inlet/cmd, fan_fresh_air/cmd, fan_exahust_air/cmd
- **without** sent: fan_fresh_air/cmd, fan_exahust_air/cmd, heater_valve/cmd

**With:** The system is operating in an **anomaly** state, characterized by unusual variability in the controller's set points compared to its typical stable operation. Specifically, the **exhaust air temperature set point** (air_temperature__required_value__exahust_air_inlet) is swinging with a standard deviation of 0.49 degC, while the **supply fan signal** (signal__required_value__fan_fresh_air) and **exhaust fan signal** (signal__required_value__fan_exahust_air) are swinging with a standard deviation of 24.4%, significantly higher than their usual 0.00 values. These set points originate from the unit's controller, and such instability suggests the control logic is actively adjusting targets or experiencing noise, requiring a check of the controller's set point stability and signal integrity.

**Without:** The system is in an **anomaly** state, characterized by the supply (fresh-air) fan signal (signal__required_value__fan_fresh_air) swinging with a standard deviation of 24.4% and the exhaust fan signal (signal__required_value__fan_exahust_air) swinging with a standard deviation of 24.4%, compared to the usual 0.00% stability, while the heating coil valve signal (signal__required_value__heater_valve) averages 100.0% instead of the usual 0.00%. This indicates the fans are receiving highly variable commands and the heating coil is fully open, likely due to a control loop instability or sensor fault in the fan command channels. Check the fan command signals and the control logic for the fresh and exhaust fans to identify the source of the oscillation.

## AHU1 #5 Fri Jun 21 09:10 — no labelled fault

- **with** sent: exahust_air_inlet/cmd
- **without** sent: exahust_air_inlet/cmd, fan_exahust_air/cmd, fan_fresh_air/cmd

**With:** The system is operating in an **anomaly** state, characterized by the extract air from the zone air temperature (air_temperature__required_value__exahust_air_inlet) swinging with a standard deviation of 1.53 degC, which is significantly higher than the usual 0.00 degC observed over the past six months. This excessive variability in the controller's set point for the exhaust air temperature suggests a control loop instability or a faulty sensor reading driving the temperature requirements. To investigate, check the stability of the temperature sensor at the exhaust air inlet and review the control logic parameters for the exhaust air temperature set point.

**Without:** The system is operating in an **anomaly** state, characterized by significant variability in control setpoints that deviates from the unit's usual stable operation. Specifically, the extract air from the zone air temperature set point (air_temperature__required_value__exahust_air_inlet) swung with a standard deviation of 1.53 degC, while the exhaust fan signal (signal__required_value__fan_exahust_air) and supply (fresh-air) fan signal (signal__required_value__fan_fresh_air) both swung with a standard deviation of 7.34%. This indicates the controller is issuing highly volatile commands rather than maintaining steady targets. To investigate, check the controller logic or history for the source of these setpoint variations.

## AHU18 #1 Mon Mar 18 08:30 — no labelled fault (same points)

- **with** sent: fan_fresh_air/real, fan_exahust_air/cmd
- **without** sent: fan_fresh_air/real, fan_exahust_air/cmd

**With:** The system is operating in an **anomaly** state, characterized by the fresh-air fan running significantly less than usual while the exhaust fan signal varies wildly. Specifically, the fresh-air fan logic (logic__real_value__fan_fresh_air) averages 0.125, a sharp drop from the typical 1.00, indicating the fan is rarely active despite the unit's standard operation. Simultaneously, the exhaust fan signal (signal__required_value__fan_exahust_air) exhibits a standard deviation of 19.0%, deviating from the usual 0.00% stability. This suggests a control or sensor issue affecting the fresh-air intake and exhaust stability during this 2-hour window. To address this, verify the wiring and control signals for the fresh-air fan and inspect the exhaust fan controller for erratic command outputs.

**Without:** The system is operating in an **anomaly** state, characterized by a significant deviation from its typical six-month operational baseline. This condition is driven by the supply (fresh-air) fan logic (logic__real_value__fan_fresh_air), which averaged only 0.12 on a 0/1 scale, indicating the fan was rarely active compared to its usual 1.00 average. Concurrently, the exhaust fan signal (signal__required_value__fan_exahust_air) exhibited high variability with a standard deviation of 19.0%, contrasting sharply with the usual 0.00% stability. These irregularities in fan control and signal stability define the detected anomaly. To address this, the operator should inspect the fresh-air fan's power supply and control wiring to determine why it failed to maintain its standard operational state.

## AHU18 #2 Mon Mar 11 10:00 — no labelled fault

- **with** sent: fan_exahust_air/real, fan_fresh_air/real
- **without** sent: heater_valve/cmd, heat_recovery_bypass/cmd, heater_behind/real

**With:** The system is exhibiting an anomaly, characterized by the exhaust fan logic (logic__real_value__fan_exahust_air) and the supply fresh-air fan logic (logic__real_value__fan_fresh_air) swinging with a standard deviation of 0.20 0/1, which is somewhat more than the unit's usual 0.00 0/1 over the six-month baseline. This increased variability in the fan logic signals suggests the fans are cycling or fluctuating more than expected during this 2-hour stretch. To investigate, check the physical operation of the exhaust and fresh-air fans for any mechanical issues or control signal noise.

**Without:** The system is operating in an **anomaly** state, characterized by significant variability in the heating components compared to the unit's usual stable operation. This behavior is driven by the heating coil valve signal (signal__required_value__heater_valve), which swung with a standard deviation of 21.7%—far exceeding the usual 0.00%—and the heat-recovery bypass damper signal (signal__required_value__heat_recovery_bypass), which varied with a standard deviation of 20.1% against a usual 0.00%. Consequently, the water temperature leaving the heating coil (water_temperature__real_value__heater_behind) exhibited increased instability, swinging with a standard deviation of 4.27 degC compared to the typical 0.23 degC. These deviations indicate that the heating coil valve and heat-recovery bypass damper are actively modulating or malfunctioning, causing the heater output to become erratic. To address this, the operator should inspect the control logic and physical positioning of the heating coil valve and heat-recovery bypass damper to identify the source of the excessive modulation.

## AHU18 #3 Fri Mar 01 08:00 — Dampers are closed during heating regime

- **with** sent: fan_exahust_air/real, fan_fresh_air/real
- **without** sent: heater_valve/cmd, heater/cmd, heat_recovery_bypass/cmd

**With:** The system is in an **anomaly** state, characterized by the exhaust fan (logic__real_value__fan_exahust_air) and the fresh-air fan (logic__real_value__fan_fresh_air) running at significantly lower rates than usual. The exhaust fan averaged 0.12 (0/1) and the fresh-air fan averaged 0.08 (0/1), compared to the unit's typical 1.00 for both, indicating a substantial reduction in airflow capacity during this 2-hour window. To restore normal operation, verify the physical status and control signals of the exhaust and fresh-air fans to identify why they are not running at their standard full capacity.

**Without:** The system is operating in an **anomaly** state, characterized by excessive variability in the heating control signals compared to the unit's usual stable operation. The heating coil valve signal (signal__required_value__heater_valve) is swinging with a standard deviation of 4.89%, and the required heating water temperature (water_temperature__required_value__heater) is swinging with a standard deviation of 16.6 degC, both significantly higher than the typical 0.00 values observed over the last six months. Additionally, the heat-recovery bypass damper signal (signal__required_value__heat_recovery_bypass) is swinging with a standard deviation of 33.6%, compared to its usual 0.00. These channels represent the control commands for the heating coil and heat recovery system, indicating that the controller is issuing highly volatile setpoints rather than maintaining a steady state. To address this, the operator should inspect the control logic or sensors driving the heating coil valve and heat recovery bypass to identify the source of the instability.

## AHU18 #4 Tue Apr 23 08:05 — Quick regimes cycling

- **with** sent: exahust_air_inlet/cmd
- **without** sent: heater_valve/cmd, exahust_air_inlet/cmd

**With:** The system is operating in an **anomaly** state, characterized by the exhaust air inlet temperature set point swinging with a standard deviation of 6.50 degC, which is significantly higher than the usual 0.00 degC observed over the past six months. This instability occurs in the controller's command to the exhaust air system, as the `air_temperature__required_value__exahust_air_inlet` channel represents the zone temperature set point, indicating a fluctuating target rather than a stable operational condition. To address this, the operator should check the control logic or sensor inputs driving the exhaust air temperature set point to identify the source of the variation.

**Without:** The system is operating in an **anomaly** state, characterized by significantly increased variability in the heating coil valve signal and the exhaust air temperature set point compared to the unit's usual stable operation. Specifically, the heating coil valve signal (signal__required_value__heater_valve) swung with a standard deviation of 7.39%, while the extract air from the zone air temperature set point (air_temperature__required_value__exahust_air_inlet) swung with a standard deviation of 6.50 degC and averaged 21.8 degC, which is somewhat lower than the usual 23.0 degC. This behavior indicates a departure from the normal baseline where the unit typically runs under its own control with minimal variation. To address this, the operator should inspect the control logic or sensors associated with the heating coil valve and the exhaust air temperature set point to identify the source of the instability.

## AHU18 #5 Fri May 10 08:50 — One of fan differential pressure sensor tubes is disconnected

- **with** sent: fan_fresh_air/real
- **without** sent: heater_valve/cmd, heater/cmd, fan_fresh_air/real

**With:** The system is in an **anomaly** state, characterized by the supply (fresh-air) fan logic (logic__real_value__fan_fresh_air) averaging 0.12 during this 2-hour window, a significant deviation from the unit's usual 1.00 average. This low value indicates the fresh-air fan is not running as expected, which is a critical operational change compared to the baseline behavior where the fan typically remains active. To address this, the operator should check the physical status and control signals of the fresh-air fan to determine why it is not engaging.

**Without:** The system is operating in an **anomaly** state, characterized by significant deviations from its usual six-month baseline behavior. The heating coil valve signal (signal__required_value__heater_valve) is swinging with a standard deviation of 20.4%, a stark contrast to the usual 0.00% stability, while the required heating water temperature (water_temperature__required_value__heater) is varying with a standard deviation of 8.16 degC against a usual 0.00 degC. Additionally, the supply fresh-air fan logic (logic__real_value__fan_fresh_air) is averaging 0.12, significantly lower than the usual 1.00. These changes indicate the unit is not running under its own control as it typically does, with the heating valve and temperature set points exhibiting excessive variability and the fresh-air fan running much less frequently than expected. To address this, the operator should inspect the control logic and valve actuators for the heating coil to identify the source of the signal instability.

## AHU23 #1 Thu Jul 11 13:25 — no labelled fault

- **with** sent: fan_fresh_air/cmd, fan_exahust_air/cmd
- **without** sent: fan_fresh_air/cmd, fan_exahust_air/cmd, heat_recovery_bypass/cmd

**With:** The system is operating in an **anomaly** state, characterized by significant variability in fan signals compared to the unit's usual stable operation. The supply (fresh-air) fan signal (signal__required_value__fan_fresh_air) swung with a standard deviation of 5.16%, and the exhaust fan signal (signal__required_value__fan_exahust_air) swung with a standard deviation of 10.3%, whereas the unit typically maintains these signals with near-zero variation. These signals are commands from the unit's controller that dictate the fan speed percentage; the observed instability suggests the controller is actively modulating the fans at the supply and exhaust points rather than holding them at a steady setpoint. To address this, verify the control logic and setpoints for the fresh-air and exhaust fans to identify the source of the increased modulation.

**Without:** The system is operating in an **anomaly** state, characterized by significantly increased variability in fan control signals compared to the unit's usual stable operation. This behavior is driven by the supply (fresh-air) fan signal (signal__required_value__fan_fresh_air), which swung with a standard deviation of 5.16%, and the exhaust fan signal (signal__required_value__fan_exahust_air), which swung with a standard deviation of 10.3%, both deviating sharply from their typical 0.00% stability. Additionally, the heat-recovery bypass damper signal (signal__required_value__heat_recovery_bypass) exhibited a standard deviation of 49.5%, indicating substantial fluctuation in the bypass logic. These signals are commands from the unit's controller that dictate fan speeds and damper positions, and their erratic movement suggests a control loop instability or sensor noise affecting the air handling unit's airflow management. To address this, the operator should inspect the control wiring and sensor inputs for the fresh-air and exhaust fans to identify the source of the signal noise.

## AHU23 #2 Mon Mar 11 10:40 — no labelled fault

- **with** sent: fan_exahust_air/real, fan_fresh_air/real
- **without** sent: heater/cmd, fan_exahust_air/real, heater_valve/cmd

**With:** The system is operating in an **anomaly** state, characterized by significant variability in the exhaust and fresh-air fans compared to the unit's usual stable operation. The **exhaust fan logic (logic__real_value__fan_exahust_air)** swung with a standard deviation of 0.20, and the **fresh-air fan logic (logic__real_value__fan_fresh_air)** also swung with a standard deviation of 0.20, whereas the unit typically maintains a standard deviation of 0.00 for both. This erratic behavior occurs in the fan control logic, which dictates the operational state of the exhaust and supply air handlers. To address this, check the fan control wiring and logic inputs for intermittent faults or noise.

**Without:** The system is operating in an **anomaly** state, characterized by excessive variability in the heating water temperature set point, the exhaust fan status, and the heating coil valve signal compared to the unit's usual stable operation. Specifically, the heating water temperature (water_temperature__required_value__heater) swung with a standard deviation of 9.80 degC, while the exhaust fan logic (logic__real_value__fan_exahust_air) varied with a standard deviation of 0.20, and the heating coil valve signal (signal__required_value__heater_valve) varied with a standard deviation of 27.1%. These channels represent the control set points and actuator signals for the heating coil and exhaust system, respectively. To address this instability, verify the control logic inputs and sensor readings for the heating water temperature set point and valve signals.

## AHU23 #3 Tue Apr 16 09:05 — Quick regimes cycling

- **with** sent: exahust_air_inlet/cmd
- **without** sent: exahust_air_inlet/cmd, heater_valve/cmd, supply_air_outlet/real

**With:** The system is operating in an **anomaly** state, characterized by the exhaust air inlet temperature set point (air_temperature__required_value__exahust_air_inlet) swinging with a standard deviation of 4.46 degC, which is significantly higher than the usual 0.00 degC observed during normal operation. This instability in the controller's command signal for the zone temperature set point suggests a configuration issue or sensor fault at the unit's control level, requiring an immediate check of the thermostat or control logic.

**Without:** The system is operating in an **anomaly** state, characterized by excessive variability in control signals compared to the unit's usual stable operation. The **extract air from the zone air temperature set point** (air_temperature__required_value__exahust_air_inlet) is swinging with a standard deviation of 4.46 degC, and the **heating coil valve signal** (signal__required_value__heater_valve) is varying with a standard deviation of 18.4%, both significantly higher than the typical 0.00 deviation. Additionally, the **supply air leaving the unit air temperature** (air_temperature__real_value__supply_air_outlet) is showing increased instability with a standard deviation of 2.84 degC. These deviations indicate that the control loops for the exhaust air temperature and heating valve are not holding steady, causing the supply air temperature to fluctuate. To address this, the operator should inspect the control logic and sensor inputs for the exhaust air temperature set point and the heating coil valve to identify the source of the instability.

## AHU23 #4 Tue Jun 25 13:05 — no labelled fault

- **with** sent: fan_exahust_air/cmd, fan_fresh_air/cmd
- **without** sent: fan_fresh_air/cmd, fan_exahust_air/cmd, chiller/cmd

**With:** The system is operating in an **anomaly** state, characterized by significant variability in fan command signals compared to the unit's usual stable operation. Specifically, the exhaust fan signal (signal__required_value__fan_exahust_air) swung with a standard deviation of 8.58%, and the supply (fresh-air) fan signal (signal__required_value__fan_fresh_air) swung with a standard deviation of 4.29%, whereas the unit typically maintains these signals with a standard deviation of 0.00%. These signals are commands from the unit's controller that dictate the fan speed percentage; the observed instability suggests the controller is actively modulating fan speeds rather than holding them steady. To address this, verify the control logic and setpoints for the exhaust and fresh-air fans to identify the source of the increased modulation.

**Without:** The system is operating in an **anomaly** state, characterized by significant variability in fan control signals compared to the unit's typical stable operation. Specifically, the supply (fresh-air) fan signal (signal__required_value__fan_fresh_air) swung with a standard deviation of 4.29%, and the exhaust fan signal (signal__required_value__fan_exahust_air) swung with a standard deviation of 8.58%, whereas the unit usually maintains these signals with near-zero variation. Additionally, the cooling logic (logic__required_value__chiller) averaged 1.00, indicating a higher demand than the usual 0.00 average. These anomalies occur in the fan control and cooling demand channels, suggesting the unit is experiencing irregular load or control instability during this 2-hour window. The operator should inspect the fan control circuits and cooling load sensors for intermittent faults or external disturbances causing these signal swings.

## AHU23 #5 Tue Mar 12 09:10 — no labelled fault

- **with** sent: fan_exahust_air/real, fan_fresh_air/real
- **without** sent: heater/cmd, fan_exahust_air/real, heater_valve/cmd

**With:** The system is operating in an **anomaly** state, characterized by the exhaust fan logic (logic__real_value__fan_exahust_air) and the supply (fresh-air) fan logic (logic__real_value__fan_fresh_air) swinging with a standard deviation of 0.20, which is significantly higher than the unit's usual 0.00 standard deviation. This erratic behavior occurs during the 2-hour window from 09:10 to 11:05 on 2019-03-12, indicating that the fans are cycling on and off more frequently than normal. Since these fans are responsible for extracting air from the zone and supplying fresh air, this instability suggests a control loop issue or sensor fault affecting fan operation. The operator should inspect the fan control logic and sensor inputs to identify the source of the increased cycling.

**Without:** The system is operating in an **anomaly** state, characterized by excessive variability in the heating control loop compared to its usual stable operation. The heating water temperature set point (water_temperature__required_value__heater) is swinging with a standard deviation of 7.52 degC, while the exhaust fan logic (logic__real_value__fan_exahust_air) varies with a standard deviation of 0.20, and the heating coil valve signal (signal__required_value__heater_valve) varies with a standard deviation of 20.4%. These channels represent the core heating control logic and actuation, indicating a departure from the typical steady-state behavior where these values usually hold constant. To investigate the source of this instability, check the control system logs for the heating water temperature set point and valve signal commands during the 09:10 to 11:05 window.

## AHU24 #1 Mon Jun 10 12:15 — Heating pump is ON and valve is opened during ventilate regime

- **with** sent: fan_fresh_air/cmd, fan_exahust_air/cmd, exahust_air_inlet/cmd
- **without** sent: fan_fresh_air/cmd, fan_exahust_air/cmd

**With:** The system is operating in an **anomaly** state, characterized by the supply (fresh-air) fan signal (signal__required_value__fan_fresh_air) averaging 97.0% and the exhaust fan signal (signal__required_value__fan_exahust_air) averaging 97.0%, both significantly lower than the usual 100.0% baseline, while the extract air from the zone air temperature set point (air_temperature__required_value__exahust_air_inlet) exhibits a standard deviation of 1.39 degC compared to the usual 0.00 degC. This indicates the fans are not running at full capacity and the temperature set point is unstable, suggesting a control loop issue or sensor drift affecting the air handling unit's ability to maintain consistent airflow and thermal conditions. To address this, verify the physical position of the fresh-air and exhaust dampers and inspect the temperature sensors at the zone inlet for calibration errors.

**Without:** The system is operating in an **anomaly** state, characterized by the supply (fresh-air) fan signal (signal__required_value__fan_fresh_air) averaging 97.0%—significantly lower than the usual 100.0%—and the exhaust fan signal (signal__required_value__fan_exahust_air) exhibiting a standard deviation of 14.9%, a marked increase from the typical 0.00%. This deviation in fan command levels and stability suggests the fans are not running at their full expected capacity or with their usual consistency. To investigate, check the physical fan controls and the upstream command signals to determine why the fresh-air fan is under-performing and the exhaust fan is oscillating.

## AHU24 #2 Thu Jul 18 04:05 — no labelled fault

- **with** sent: fan_fresh_air/cmd, fan_exahust_air/cmd
- **without** sent: heater/cmd, fan_exahust_air/cmd, fan_fresh_air/cmd

**With:** The system is operating in an **anomaly** state, characterized by the supply (fresh-air) fan signal (signal__required_value__fan_fresh_air) averaging 97.8% and the exhaust fan signal (signal__required_value__fan_exahust_air) averaging 97.8%, both significantly lower than the unit's usual 100.0% baseline. This deviation occurs across the entire 2-hour window (rows 0-23), indicating a consistent reduction in fan command levels compared to typical operation. To investigate, check the controller logs for any recent setpoint adjustments or communication errors affecting the fan signal outputs.

**Without:** The system is operating in an **anomaly** state, characterized by significantly higher variability in the heating water temperature set point and reduced fan efficiency compared to the unit's usual baseline. This deviation is driven by the **heating water temperature (degC)** (water_temperature__required_value__heater), which swung with a standard deviation of 27.4 degC during this 2-hour window, a stark contrast to the usual 0.15 degC, indicating unstable thermal demands or control loops. Concurrently, the **exhaust fan signal (%)** (signal__required_value__fan_exahust_air) averaged 97.8%, which is much lower than the typical 100.0%, suggesting the fans are not running at their full commanded capacity or are experiencing a performance drop. Similarly, the **supply (fresh-air) fan signal (%)** (signal__required_value__fan_fresh_air) also averaged 97.8%, mirroring the exhaust fan's reduced output. These changes occur within the unit's air handling and heating subsystems, where the heating water temperature set point is managed and the fans circulate air. To address this, the operator should inspect the heating control logic for instability and verify the fan drive mechanisms or sensors to ensure they are responding correctly to commands.

## AHU24 #3 Tue Aug 06 04:10 — no labelled fault

- **with** sent: fan_exahust_air/cmd, fan_fresh_air/cmd
- **without** sent: heater/cmd, fan_fresh_air/cmd, fan_exahust_air/cmd

**With:** The system is operating in an **anomaly** state, characterized by significant instability in the fan control signals during the 2-hour window from 04:10 to 06:05. The **exhaust fan signal** (signal__required_value__fan_exahust_air) and the **supply (fresh-air) fan signal** (signal__required_value__fan_fresh_air) exhibited a standard deviation of 14.6%, a sharp increase from the unit's usual 0.00% stability. These signals, which are commands from the unit's controller to the fans, swung widely instead of holding steady, indicating a control loop issue or external interference affecting the fan setpoints. To resolve this, the operator should inspect the control logic and communication lines for the exhaust and fresh-air fans to identify the source of the signal instability.

**Without:** The system is operating in an **anomaly** state, characterized by excessive variability in the heating and fan control signals compared to the unit's usual stable operation. Specifically, the heating water temperature set point (water_temperature__required_value__heater) swung with a standard deviation of 32.6 degC, and the supply fan signal (signal__required_value__fan_fresh_air) varied with a standard deviation of 14.6%, indicating significant instability in the control loop. This behavior contrasts sharply with the baseline, where the heating water temperature typically varied by only 0.15 degC and the fan signals remained steady. To address this, verify the stability of the heating water temperature set point source and inspect the fan control logic for intermittent faults or sensor noise.

## AHU24 #4 Fri Mar 29 08:40 — no labelled fault

- **with** sent: exahust_air_inlet/real, chiller/cmd, chiller_pump/cmd
- **without** sent: exahust_air_inlet/real, heater/cmd

**With:** The system is operating in an **anomaly** state, characterized by significantly increased variability in the exhaust air temperature and control logic compared to the unit's usual stable operation. The exhaust air temperature (air_temperature__real_value__exahust_air_inlet) swung with a standard deviation of 53.0 degC, far exceeding the usual 0.14 degC, while the cooling logic (logic__required_value__chiller) and cooling coil pump logic (logic__required_value__chiller_pump) also showed increased variability with standard deviations of 0.41, compared to the usual 0.00. This indicates the unit is not running under its own control as it typically does, with the fans and coils behaving erratically rather than maintaining steady set points. To address this, check the sensors and control loops for the exhaust air temperature and cooling logic to identify the source of the instability.

**Without:** The system is operating in an **anomaly** state, characterized by significantly higher variability and temperature levels than the unit's usual baseline. The exhaust air temperature (air_temperature__real_value__exahust_air_inlet) is swinging with a standard deviation of 53.0 degC and averaging 118.3 degC, compared to the usual 0.14 degC and 23.0 degC respectively, indicating severe thermal instability in the zone exhaust. Additionally, the heating water temperature set point (water_temperature__required_value__heater) is swinging with a standard deviation of 27.7 degC, compared to the usual 0.15 degC, suggesting erratic control demands on the heating coil. These deviations from the six-month operational norm confirm the anomaly detection. The operator should inspect the heating control logic and the zone exhaust airflow sensors for potential calibration errors or sensor failures.

## AHU24 #5 Wed Aug 28 19:30 — no labelled fault

- **with** sent: fan_exahust_air/cmd, fan_fresh_air/cmd
- **without** sent: exahust_air_inlet/real, fan_fresh_air/cmd, fan_exahust_air/cmd

**With:** The system is operating in an **anomaly** state, characterized by the exhaust and fresh-air fan signals swinging with a standard deviation of 3.86% each, which is significantly higher than the unit's usual 0.00% stability. This increased variability occurs in the **signal__required_value__fan_exahust_air** (exhaust fan signal in %) and **signal__required_value__fan_fresh_air** (supply (fresh-air) fan signal in %), which are commands from the unit's controller. To investigate the source of this instability, check the controller logs for recent setpoint adjustments or communication errors affecting these specific fan commands.

**Without:** The system is operating in an **anomaly** state, characterized by the exhaust air inlet temperature averaging 25.6 degC—significantly higher than the usual 23.0 degC—and the fresh-air and exhaust fan signals swinging with a standard deviation of 3.86% compared to the usual 0.00%. This indicates the unit is running with elevated exhaust temperatures and unstable fan command levels, unlike its typical steady operation. To address this, check the exhaust air duct for blockages or sensor drift and verify the fan control logic for instability.

