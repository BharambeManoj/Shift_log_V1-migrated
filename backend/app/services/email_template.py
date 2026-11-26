"""
Bosch Dark-Themed Outlook-Compatible HTML Email Template Builder

Built to match the supplied dark Bosch reference screenshot.
Uses nested HTML tables, explicit bgcolor attributes, inline CSS,
and HTML escaping for Outlook compatibility.

No CSS Grid, Flexbox, JavaScript, external stylesheets,
CSS variables, or contenteditable.
"""

import html
import re
import urllib.parse
from typing import Any, Dict


PALETTE = {
    "outer_bg": "#121214",
    "container_bg": "#1C1C1E",
    "header_bg": "#18181B",
    "card_bg": "#26262A",
    "border": "#38383D",
    "text_primary": "#F5F5F5",
    "text_secondary": "#A1A1AA",
    "bosch_red": "#E20015",
    "success_green": "#00884A",
    "success_bg": "#0F3D24",
    "success_text": "#4ADE80",
    "warning_amber": "#D97706",
    "warning_bg": "#3A2807",
    "warning_text": "#F59E0B",
    "failure_red": "#E20015",
    "failure_bg": "#3B1014",
    "failure_text": "#F87171",
}


SUPERGRAPHIC_SEGMENTS = [
    ("18%", "#E20015"),
    ("16%", "#9E2896"),
    ("18%", "#005691"),
    ("16%", "#008ECF"),
    ("16%", "#00A8B0"),
    ("16%", "#00884A"),
]


def _supergraphic_bar() -> str:
    cells = "".join(
        f'<td width="{w}" height="4" bgcolor="{c}" '
        f'style="background-color:{c};height:4px;font-size:1px;'
        f'line-height:4px;mso-line-height-rule:exactly;">&nbsp;</td>'
        for w, c in SUPERGRAPHIC_SEGMENTS
    )

    return (
        '<tr>'
        '<td bgcolor="#18181B" '
        'style="background-color:#18181B;padding:0;margin:0;'
        'line-height:4px;mso-line-height-rule:exactly;">'
        '<table width="100%" cellpadding="0" cellspacing="0" '
        'border="0" style="border-collapse:collapse;">'
        f'<tr>{cells}</tr>'
        '</table>'
        '</td>'
        '</tr>'
    )


def _badge(label: str, bg: str, fg: str, border: str) -> str:
    return (
        f'<span style="display:inline-block;padding:4px 10px;'
        f'background-color:{bg};color:{fg};'
        f'border:1px solid {border};font-size:11px;'
        f'font-weight:700;line-height:1.2;white-space:nowrap;">'
        f'{label}</span>'
    )


def _kpi_card(idx: int, kpi: Any) -> str:

    p = PALETTE

    k_name = html.escape(
        str(getattr(kpi, "kpi_name", None) or f"KPI #{idx}")
    )

    t_val = getattr(kpi, "target_value", None)
    a_val = getattr(kpi, "actual_value", None)

    k_target = (
        html.escape(str(t_val))
        if t_val is not None else "N/A"
    )

    k_actual = (
        html.escape(str(a_val))
        if a_val is not None else "N/A"
    )

    direction_raw = getattr(
        kpi,
        "measurement_direction",
        "higher_is_better"
    )

    k_dir = (
        "Higher Is Better"
        if direction_raw == "higher_is_better"
        else "Lower Is Better"
    )

    k_achieved = (
        str(getattr(kpi, "target_outcome", "")).lower()
        == "achieved"
    )

    if k_achieved:

        num_badge = _badge(
            f"KPI #{idx}",
            p["success_bg"],
            p["success_text"],
            p["success_green"]
        )

        status_badge = _badge(
            "&bull; Target Achieved",
            p["success_bg"],
            p["success_text"],
            p["success_green"]
        )

    else:

        num_badge = _badge(
            f"KPI #{idx}",
            p["failure_bg"],
            p["failure_text"],
            p["failure_red"]
        )

        status_badge = _badge(
            "&bull; Not Achieved",
            p["failure_bg"],
            p["failure_text"],
            p["failure_red"]
        )

    failure_row = ""

    if not k_achieved:

        reason = html.escape(
            str(
                getattr(kpi, "reason_not_achieved", None)
                or "N/A"
            )
        ).replace("\r\n", "\n").replace("\n", "<br/>")

        action = html.escape(
            str(
                getattr(kpi, "corrective_action", None)
                or getattr(
                    kpi,
                    "next_shift_instructions",
                    None
                )
                or "N/A"
            )
        )

        person = html.escape(
            str(
                getattr(kpi, "responsible_person", None)
                or "N/A"
            )
        )

        target_date = html.escape(
            str(
                getattr(kpi, "target_completion_date", None)
                or "Next Shift"
            )
        )

        failure_row = f"""
        <tr>
          <td bgcolor="{p['failure_bg']}"
              style="background-color:{p['failure_bg']};
              padding:12px 16px;
              border-top:1px solid {p['border']};
              border-left:3px solid {p['failure_red']};">

            <table width="100%" cellpadding="0"
                   cellspacing="0" border="0"
                   style="border-collapse:collapse;">

              <tr>
                <td width="50%" valign="top"
                    style="padding:2px 8px 6px 0;
                    font-size:12px;
                    color:{p['text_primary']};
                    line-height:1.4;">

                  <span style="color:{p['failure_text']};
                               font-weight:700;">
                    Reason:
                  </span>
                  <br/>{reason}

                </td>

                <td width="50%" valign="top"
                    style="padding:2px 0 6px 8px;
                    font-size:12px;
                    color:{p['text_primary']};
                    line-height:1.4;">

                  <span style="color:{p['failure_text']};
                               font-weight:700;">
                    Corrective Action:
                  </span>
                  <br/>{action}

                </td>
              </tr>

              <tr>
                <td width="50%" valign="top"
                    style="padding:2px 8px 0 0;
                    font-size:12px;
                    color:{p['text_primary']};">

                  <span style="color:{p['failure_text']};
                               font-weight:700;">
                    Responsible Person:
                  </span>
                  {person}

                </td>

                <td width="50%" valign="top"
                    style="padding:2px 0 0 8px;
                    font-size:12px;
                    color:{p['text_primary']};">

                  <span style="color:{p['failure_text']};
                               font-weight:700;">
                    Target Date:
                  </span>
                  {target_date}

                </td>
              </tr>

            </table>
          </td>
        </tr>
        """

    return f"""
    <table width="100%"
           cellpadding="0"
           cellspacing="0"
           border="0"
           bgcolor="{p['card_bg']}"
           style="background-color:{p['card_bg']};
           border:1px solid {p['border']};
           border-collapse:collapse;">

      <tr>
        <td bgcolor="{p['card_bg']}"
            style="background-color:{p['card_bg']};
            padding:12px 16px 8px 16px;">

          <table width="100%"
                 cellpadding="0"
                 cellspacing="0"
                 border="0">

            <tr>
              <td valign="middle">
                {num_badge}
              </td>

              <td align="right" valign="middle">
                {status_badge}
              </td>
            </tr>

          </table>
        </td>
      </tr>

      <tr>
        <td bgcolor="{p['card_bg']}"
            style="background-color:{p['card_bg']};
            padding:6px 16px 14px 16px;">

          <table width="100%"
                 cellpadding="0"
                 cellspacing="0"
                 border="0"
                 style="border-collapse:collapse;">

            <tr bgcolor="{p['card_bg']}">

              <td width="38%"
                  bgcolor="{p['card_bg']}"
                  style="padding-bottom:6px;
                  border-bottom:1px solid {p['border']};
                  font-size:10px;
                  font-weight:700;
                  text-transform:uppercase;
                  letter-spacing:0.6px;
                  color:{p['text_secondary']};">
                KPI
              </td>

              <td width="18%"
                  align="center"
                  bgcolor="{p['card_bg']}"
                  style="background-color:{p['card_bg']};
                  padding-bottom:6px;
                  border-bottom:1px solid {p['border']};
                  font-size:10px;
                  font-weight:700;
                  text-transform:uppercase;
                  letter-spacing:0.6px;
                  color:{p['text_secondary']};">
                TARGET
              </td>

              <td width="18%"
                  align="center"
                  bgcolor="{p['card_bg']}"
                  style="background-color:{p['card_bg']};
                  padding-bottom:6px;
                  border-bottom:1px solid {p['border']};
                  font-size:10px;
                  font-weight:700;
                  text-transform:uppercase;
                  letter-spacing:0.6px;
                  color:{p['text_secondary']};">
                ACTUAL
              </td>

              <td width="26%"
                  align="right"
                  bgcolor="{p['card_bg']}"
                  style="background-color:{p['card_bg']};
                  padding-bottom:6px;
                  border-bottom:1px solid {p['border']};
                  font-size:10px;
                  font-weight:700;
                  text-transform:uppercase;
                  letter-spacing:0.6px;
                  color:{p['text_secondary']};">
                DIRECTION
              </td>

            </tr>

            <tr bgcolor="{p['card_bg']}">

              <td bgcolor="{p['card_bg']}"
                  style="background-color:{p['card_bg']};
                  padding-top:10px;
                  font-size:13px;
                  font-weight:700;
                  color:{p['text_primary']};">
                {k_name}
              </td>

              <td align="center"
                  bgcolor="{p['card_bg']}"
                  style="background-color:{p['card_bg']};
                  padding-top:10px;
                  font-size:13px;
                  font-weight:600;
                  color:{p['text_secondary']};">
                {k_target}
              </td>

              <td align="center"
                  bgcolor="{p['card_bg']}"
                  style="background-color:{p['card_bg']};
                  padding-top:10px;
                  font-size:13px;
                  font-weight:700;
                  color:{p['text_primary']};">
                {k_actual}
              </td>

              <td align="right"
                  bgcolor="{p['card_bg']}"
                  style="background-color:{p['card_bg']};
                  padding-top:10px;
                  font-size:12px;
                  font-weight:600;
                  color:{p['text_secondary']};">
                {k_dir}
              </td>

            </tr>

          </table>
        </td>
      </tr>

      {failure_row}

    </table>
    """


def build_bosch_shift_email(
    log_detail: Any,
    logo_src: str = None
) -> Dict[str, str]:

    """Generates Bosch dark-themed Outlook-compatible email."""

    p = PALETTE

    display_id = html.escape(
        str(
            getattr(log_detail, "log_id", None)
            or f"#{log_detail.id}"
        )
    )

    main_dept_raw = str(
        getattr(log_detail, "main_department_name", None)
        or getattr(log_detail, "department_name", None)
        or "Department"
    )

    sub_dept_raw = str(
        getattr(log_detail, "sub_department_name", None)
        or getattr(log_detail, "department_name", None)
        or "General"
    )

    sub_dept_clean = re.sub(
        rf"^{re.escape(main_dept_raw)}\s*[-–:|/]\s*",
        "",
        sub_dept_raw,
        flags=re.IGNORECASE
    ).strip() or sub_dept_raw

    main_dept = html.escape(main_dept_raw)
    sub_dept = html.escape(sub_dept_clean)

    dept_code = html.escape(
        str(getattr(log_detail, "department_code", None) or "")
    )

    shift_date = html.escape(
        str(getattr(log_detail, "shift_date", None) or "")
    )

    shift_type_raw = str(
        getattr(log_detail, "shift_type", "first") or "first"
    ).lower()

    supervisor_name = html.escape(
        str(getattr(log_detail, "supervisor_name", None) or "")
    )

    ack_to_name = html.escape(
        str(
            getattr(log_detail, "acknowledge_to_name", None)
            or "Unassigned"
        )
    )

    ack_by_name = html.escape(
        str(getattr(log_detail, "acknowledged_by_name", None) or "")
    )

    ack_at_raw = str(
        getattr(log_detail, "acknowledged_at", None) or ""
    )

    ack_at = (
        html.escape(
            ack_at_raw.replace("T", " ").replace("Z", " UTC").strip()
        )
        if ack_at_raw else ""
    )

    shift_labels = {
        "first": (
            "First Shift (A)",
            p["warning_bg"],
            p["warning_text"],
            p["warning_amber"]
        ),
        "second": (
            "Second Shift (B)",
            p["header_bg"],
            p["text_primary"],
            p["border"]
        ),
        "third": (
            "Third Shift (C)",
            p["header_bg"],
            p["text_secondary"],
            p["border"]
        ),
    }

    shift_label, shift_bg, shift_fg, shift_border = shift_labels.get(
        shift_type_raw,
        (
            f"{shift_type_raw.capitalize()} Shift",
            p["header_bg"],
            p["text_primary"],
            p["border"]
        )
    )

    is_achieved = (
        str(getattr(log_detail, "target_outcome", "")).lower()
        == "achieved"
    )

    outcome_label = (
        "Target Achieved"
        if is_achieved
        else "Target Not Achieved"
    )

    outcome_short = (
        "ACHIEVED"
        if is_achieved
        else "NOT ACHIEVED"
    )

    outcome_bg = (
        p["success_bg"]
        if is_achieved
        else p["failure_bg"]
    )

    outcome_fg = (
        p["success_text"]
        if is_achieved
        else p["failure_text"]
    )

    outcome_border = (
        p["success_green"]
        if is_achieved
        else p["failure_red"]
    )

    outcome_badge = _badge(
        f"&bull; {outcome_label}",
        outcome_bg,
        outcome_fg,
        outcome_border
    )

    is_ack = (
        str(getattr(log_detail, "handover_status", "")).lower()
        == "acknowledged"
        or bool(ack_by_name)
    )

    if is_ack:

        ack_badge = _badge(
            "&#10003; Acknowledged",
            p["success_bg"],
            p["success_text"],
            p["success_green"]
        )

        ack_note = (
            f"Acknowledged by {ack_by_name}"
            + (f" ({ack_at})" if ack_at else "")
        )

        ack_note_color = p["success_text"]

    else:

        ack_badge = _badge(
            "&#9201; Pending Acknowledge",
            p["warning_bg"],
            p["warning_text"],
            p["warning_amber"]
        )

        ack_note = (
            f"Waiting for {ack_to_name} to acknowledge"
        )

        ack_note_color = p["warning_text"]

    kpis_list = getattr(log_detail, "kpis", None) or []

    kpi_plural = (
        "s"
        if len(kpis_list) != 1
        else ""
    )

    kpi_cards_html = (
        "".join(
            _kpi_card(idx, k)
            for idx, k in enumerate(kpis_list, start=1)
        )
        if kpis_list
        else f"""
        <table width="100%"
               cellpadding="0"
               cellspacing="0"
               border="0"
               bgcolor="{p['card_bg']}"
               style="background-color:{p['card_bg']};
               border:1px solid {p['border']};">

          <tr>
            <td bgcolor="{p['card_bg']}"
                style="background-color:{p['card_bg']};
                padding:16px;
                text-align:center;
                color:{p['text_secondary']};
                font-size:13px;">
              No recorded KPIs for this shift.
            </td>
          </tr>

        </table>
        """
    )

    briefing_text = html.escape(
        str(
            getattr(log_detail, "briefing_summary", None)
            or "No briefing notes entered."
        )
    )

    briefing_html = briefing_text.replace("\n", "<br/>")

    if logo_src:

        logo_html = (
            f'<img src="{logo_src}" '
            f'alt="BOSCH" height="32" '
            f'style="height:32px;border:0;display:block;" />'
        )

    else:

        logo_html = (
            f'<span style="font-size:20px;'
            f'font-weight:800;'
            f'letter-spacing:1.5px;'
            f'color:{p["bosch_red"]};">'
            f'BOSCH</span>'
        )

    dept_subtitle = (
        f"{main_dept}"
        + (f" ({dept_code})" if dept_code else "")
        + f" &bull; {shift_date}"
    )

    subject = (
        f"[ShiftLog Pro] Shift Log {display_id} — "
        f"{main_dept} | {shift_date} "
        f"({shift_label.upper()}) — {outcome_short}"
    )

    html_body = f"""<!DOCTYPE html>
<html lang="en">

<head>
  <meta charset="utf-8">
  <meta name="color-scheme" content="dark">
  <meta name="supported-color-schemes" content="dark">
  <title>{subject}</title>
</head>

<body bgcolor="{p['outer_bg']}"
      style="margin:0;padding:0;
      background-color:{p['outer_bg']};
      font-family:'Segoe UI',Arial,Helvetica,sans-serif;
      color:{p['text_primary']};">

  <table width="100%"
         cellpadding="0"
         cellspacing="0"
         border="0"
         bgcolor="{p['outer_bg']}"
         style="background-color:{p['outer_bg']};
         width:100%;border-collapse:collapse;">

    <tr>
      <td align="center"
          bgcolor="{p['outer_bg']}"
          style="background-color:{p['outer_bg']};
          padding:18px 10px;">

        <table width="570"
               cellpadding="0"
               cellspacing="0"
               border="0"
               bgcolor="{p['container_bg']}"
               style="width:570px;max-width:570px;
               background-color:{p['container_bg']};
               border:1px solid {p['border']};
               border-collapse:collapse;">

          <!-- BOSCH SUPERGRAPHIC -->

          {_supergraphic_bar()}

          <!-- HEADER -->

          <tr>
            <td bgcolor="{p['header_bg']}"
                style="background-color:{p['header_bg']};
                padding:18px 20px;
                border-bottom:1px solid {p['border']};">

              <table width="100%"
                     cellpadding="0"
                     cellspacing="0"
                     border="0">

                <tr>

                  <td valign="middle">

                    <div style="font-size:22px;
                    font-weight:700;
                    color:{p['text_primary']};
                    letter-spacing:-0.3px;">

                      Shift Log {display_id}

                    </div>

                    <div style="font-size:12px;
                    color:{p['text_secondary']};
                    margin-top:4px;">

                      {dept_subtitle}

                    </div>

                  </td>

                  <td align="right" valign="middle">

                    {logo_html}

                  </td>

                </tr>

              </table>

            </td>
          </tr>

          <!-- SHIFT INFORMATION -->

          <tr>
            <td bgcolor="{p['container_bg']}"
                style="background-color:{p['container_bg']};
                padding:16px 18px 8px 18px;">

              <table width="100%"
                     cellpadding="0"
                     cellspacing="0"
                     border="0"
                     bgcolor="{p['card_bg']}"
                     style="background-color:{p['card_bg']};
                     border:1px solid {p['border']};
                     border-collapse:collapse;">

                <tr>

                  <td bgcolor="{p['card_bg']}"
                      style="background-color:{p['card_bg']};
                      padding:16px 18px;
                      border-bottom:1px solid {p['border']};">

                    <table width="100%"
                           cellpadding="0"
                           cellspacing="0"
                           border="0">

                      <tr>

                        <td width="24%" valign="top">

                          <div style="font-size:11px;
                          color:{p['text_secondary']};
                          margin-bottom:6px;">

                            &#128197; Shift Date

                          </div>

                          <div style="font-size:13px;
                          font-weight:700;
                          color:{p['text_primary']};
                          white-space:nowrap;">

                            {shift_date}

                          </div>

                        </td>

                        <td width="27%" valign="top">

                          <div style="font-size:11px;
                          color:{p['text_secondary']};
                          margin-bottom:6px;">

                            &#128337; Shift Period

                          </div>

                          <div>

                            {_badge(
                                shift_label,
                                shift_bg,
                                shift_fg,
                                shift_border
                            )}

                          </div>

                        </td>

                        <td width="24%" valign="top">

                          <div style="font-size:11px;
                          color:{p['text_secondary']};
                          margin-bottom:6px;">

                            &#128100; Supervisor

                          </div>

                          <div style="font-size:13px;
                          font-weight:700;
                          color:{p['text_primary']};">

                            {supervisor_name}

                          </div>

                        </td>

                        <td width="25%" valign="top">

                          <div style="font-size:11px;
                          color:{p['text_secondary']};
                          margin-bottom:6px;">

                            &#10003; Acknowledge Status

                          </div>

                          <div>

                            {ack_badge}

                          </div>

                        </td>

                      </tr>

                    </table>

                  </td>

                </tr>

                <!-- ACKNOWLEDGEMENT -->

                <tr>
                  <td bgcolor="{p['card_bg']}"
                      style="background-color:{p['card_bg']};
                      padding:14px 18px;
                      border-bottom:1px solid {p['border']};">

                    <table width="100%"
                           cellpadding="0"
                           cellspacing="0"
                           border="0">

                      <tr>

                        <td valign="middle">

                          <div style="font-size:11px;
                          color:{p['text_secondary']};
                          margin-bottom:4px;">

                            &#128100; Sub-Department
                            &nbsp;&bull;&nbsp;
                            Acknowledge To

                          </div>

                          <div style="font-size:13px;
                          font-weight:700;
                          color:{p['text_primary']};">

                            {sub_dept}
                            &nbsp;|&nbsp;
                            {ack_to_name}

                          </div>

                        </td>

                        <td align="right" valign="middle">

                          <span style="font-size:12px;
                          font-style:italic;
                          font-weight:700;
                          color:{ack_note_color};">

                            {ack_note}

                          </span>

                        </td>

                      </tr>

                    </table>

                  </td>
                </tr>

                <!-- OVERALL OUTCOME -->

                <tr>
                  <td bgcolor="{p['card_bg']}"
                      style="background-color:{p['card_bg']};
                      padding:14px 18px;">

                    <table width="100%"
                           cellpadding="0"
                           cellspacing="0"
                           border="0">

                      <tr>

                        <td valign="middle"
                            style="font-size:13px;
                            font-weight:700;
                            color:{p['text_primary']};">

                          Overall Shift Outcome
                          ({len(kpis_list)} KPI{kpi_plural}):

                        </td>

                        <td align="right" valign="middle">

                          {outcome_badge}

                        </td>

                      </tr>

                    </table>

                  </td>
                </tr>

              </table>

            </td>
          </tr>

          <!-- RECORDED KPIs -->

          <tr>
            <td bgcolor="{p['container_bg']}"
                style="background-color:{p['container_bg']};
                padding:8px 18px 12px 18px;">

              <div style="font-size:11px;
              font-weight:700;
              color:{p['text_secondary']};
              margin-bottom:10px;
              text-transform:uppercase;
              letter-spacing:0.8px;">

                &#9776; RECORDED SHIFT KPIS
                ({len(kpis_list)})

              </div>

              {kpi_cards_html}

            </td>
          </tr>

          <!-- BRIEFING NOTES -->

          <tr>
            <td bgcolor="{p['container_bg']}"
                style="background-color:{p['container_bg']};
                padding:5px 18px 18px 18px;">

              <div style="font-size:11px;
              font-weight:700;
              color:{p['text_secondary']};
              margin-bottom:8px;
              text-transform:uppercase;
              letter-spacing:0.8px;">

                SHIFT BRIEFING &amp; HANDOVER NOTES

              </div>

              <table width="100%"
                     cellpadding="0"
                     cellspacing="0"
                     border="0"
                     bgcolor="{p['card_bg']}"
                     style="background-color:{p['card_bg']};
                     border:1px solid {p['border']};
                     border-left:3px solid {p['success_green']};">

                <tr>

                  <td style="padding:14px 16px;
                  font-size:13px;
                  line-height:1.6;
                  color:{p['text_primary']};">

                    {briefing_html}

                  </td>

                </tr>

              </table>

            </td>
          </tr>

          <!-- FOOTER -->

          <tr>
            <td bgcolor="{p['header_bg']}"
                style="background-color:{p['header_bg']};
                padding:14px 24px;
                border-top:1px solid {p['border']};
                font-size:11px;
                color:{p['text_secondary']};
                text-align:center;">

              <strong style="color:{p['bosch_red']};">
                BOSCH
              </strong>

              &bull; Bosch Manufacturing Operations
              &bull;

              <strong style="color:{p['text_primary']};">
                ShiftLog Pro
              </strong>

              &bull; Confidential

            </td>
          </tr>

        </table>

      </td>
    </tr>

  </table>

</body>
</html>
"""

    plain_lines = [
        f"Shift Log: {display_id}",
        f"Main Department: {main_dept}",
        f"Sub-Department: {sub_dept}",
        f"Shift Date: {shift_date}",
        f"Shift: {shift_label}",
        f"Supervisor: {supervisor_name}",
        f"Acknowledge Status: {ack_note}",
        f"Status: {outcome_label}",
        "",
        f"--- Recorded KPIs ({len(kpis_list)}) ---",
    ]

    for idx, k in enumerate(kpis_list, start=1):

        k_name = (
            getattr(k, "kpi_name", None)
            or f"KPI #{idx}"
        )

        t_val = getattr(k, "target_value", None)
        a_val = getattr(k, "actual_value", None)

        k_out = str(
            getattr(k, "target_outcome", "")
        ).replace("_", " ").title()

        plain_lines.append(
            f"{idx}. {k_name} | Target: {t_val} "
            f"| Actual: {a_val} -> {k_out}"
        )

        if str(
            getattr(k, "target_outcome", "")
        ).lower() != "achieved":

            reason_plain = str(
                getattr(k, "reason_not_achieved", None) or "N/A"
            ).replace("\r\n", "\n").replace("\n", "\n   ")
            plain_lines.append(
                f"   Reason: "
                f"{reason_plain}"
            )

            plain_lines.append(
                f"   Corrective Action: "
                f"{getattr(k, 'corrective_action', None) or getattr(k, 'next_shift_instructions', 'N/A')}"
            )

            plain_lines.append(
                f"   Responsible: "
                f"{getattr(k, 'responsible_person', 'N/A')} "
                f"| Target Date: "
                f"{getattr(k, 'target_completion_date', 'Next Shift')}"
            )

    plain_lines.extend([
        "",
        "--- Briefing Notes ---",
        str(
            getattr(log_detail, "briefing_summary", None)
            or ""
        )
    ])

    body_plain = "\n".join(plain_lines)

    mailto_url = (
        f"mailto:?subject={urllib.parse.quote(subject)}"
        f"&body={urllib.parse.quote(body_plain)}"
    )

    return {
        "subject": subject,
        "html_body": html_body,
        "plain_body": body_plain,
        "log_id": (
            getattr(log_detail, "log_id", None)
            or f"#{log_detail.id}"
        ),
        "mailto_url": mailto_url,
    }


# Backward-compatible function name.
build_shift_log_email_html = build_bosch_shift_email