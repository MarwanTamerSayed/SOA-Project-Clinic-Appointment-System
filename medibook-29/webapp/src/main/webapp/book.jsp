<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="medibook.Config, com.google.gson.JsonObject" %>
<%@ include file="/WEB-INF/esc.jspf" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect("login");
        return;
    }
    JsonObject doctor = (JsonObject) request.getAttribute("doctor");
    JsonObject slot = (JsonObject) request.getAttribute("slot");
    JsonObject quote = (JsonObject) request.getAttribute("quote");
    if (doctor == null || slot == null || quote == null) {
        response.sendRedirect("index");
        return;
    }
    String doctorId = (String) request.getAttribute("doctorId");
    String slotId = (String) request.getAttribute("slotId");
    String plan = quote.has("insurance_plan") && !quote.get("insurance_plan").isJsonNull()
            ? quote.get("insurance_plan").getAsString()
            : "None";
    Object patientName = session.getAttribute("patient_name");
%>
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title><%= esc(Config.clinicName()) %> - Confirm booking</title>
<link rel="stylesheet" href="style.css">
</head>
<body>

<div class="nav">
    <strong><%= esc(Config.clinicName()) %></strong>
    <a href="index">Doctors</a>
    Logged in as <%= esc(patientName == null ? "" : patientName.toString()) %>
    <a href="logout">Log out</a>
</div>

<h1>Confirm your booking</h1>

<h2>The appointment</h2>
<table>
    <tr><td>Doctor</td><td><%= esc(doctor.get("name").getAsString()) %></td></tr>
    <tr><td>Specialty</td><td><%= esc(doctor.get("specialty").getAsString()) %></td></tr>
    <tr><td>Room</td><td><%= esc(doctor.has("room") && !doctor.get("room").isJsonNull()
                            ? doctor.get("room").getAsString() : "") %></td></tr>
    <tr><td>Date</td><td><%= esc(slot.get("slot_date").getAsString()) %></td></tr>
    <tr><td>Start time</td><td><%= esc(slot.get("start_time").getAsString()) %></td></tr>
</table>

<h2>The price</h2>
<table>
    <tr>
        <th>Item</th>
        <th class="money">Amount</th>
    </tr>
    <tr>
        <td>Consultation fee</td>
        <td class="money"><%= String.format(java.util.Locale.US, "%.2f EGP",
                quote.get("consultation_fee").getAsDouble()) %></td>
    </tr>
    <tr>
        <td>Loyalty discount</td>
        <td class="money"><% double loyalty = quote.get("loyalty_discount").getAsDouble();
                if (loyalty > 0) { %>-<% } %><%= String.format(java.util.Locale.US, "%.2f EGP", loyalty) %></td>
    </tr>
    <tr>
        <td>Insurance (<%= esc(plan) %>)</td>
        <td class="money"><% double covered = quote.get("insurance_covered").getAsDouble();
                if (covered > 0) { %>-<% } %><%= String.format(java.util.Locale.US, "%.2f EGP", covered) %></td>
    </tr>
    <tr>
        <td>Booking fee</td>
        <td class="money"><%= String.format(java.util.Locale.US, "%.2f EGP",
                quote.get("booking_fee").getAsDouble()) %></td>
    </tr>
    <tr>
        <td><strong>Total you pay</strong></td>
        <td class="money"><strong><%= String.format(java.util.Locale.US, "%.2f EGP",
                quote.get("total").getAsDouble()) %></strong></td>
    </tr>
</table>

<h2>The reason for the visit</h2>
<form method="post" action="book">
    <input type="hidden" name="doctor_id" value="<%= esc(doctorId) %>">
    <input type="hidden" name="slot_id" value="<%= esc(slotId) %>">
    <label>Reason
        <textarea name="reason" rows="3" cols="42" required
                  placeholder="For example: chest pain"></textarea>
    </label>
    <button type="submit">Confirm and book</button>
    <a href="slots?doctor_id=<%= esc(doctorId) %>">Choose another slot</a>
</form>

</body>
</html>
