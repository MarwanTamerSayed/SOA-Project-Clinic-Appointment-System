<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="medibook.Config, com.google.gson.JsonObject" %>
<%@ include file="/WEB-INF/esc.jspf" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect("login");
        return;
    }
    JsonObject booking = (JsonObject) request.getAttribute("booking");
    if (booking == null) {
        response.sendRedirect("index");
        return;
    }
    JsonObject doctor = booking.getAsJsonObject("doctor");
    JsonObject slot = booking.getAsJsonObject("slot");
    JsonObject invoice = booking.getAsJsonObject("invoice");
    String notification = booking.get("notification").getAsString();
    Object patientName = session.getAttribute("patient_name");
%>
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title><%= esc(Config.clinicName()) %> - Booking confirmed</title>
<link rel="stylesheet" href="style.css">
</head>
<body>

<div class="nav">
    <strong><%= esc(Config.clinicName()) %></strong>
    <a href="index">Doctors</a>
    Logged in as <%= esc(patientName == null ? "" : patientName.toString()) %>
    <a href="logout">Log out</a>
</div>

<h1 class="ok">Your appointment is confirmed</h1>
<p>Appointment number <strong>#<%= booking.get("appointment_id").getAsInt() %></strong>
   - status <%= esc(booking.get("status").getAsString()) %></p>

<table>
    <tr><td>Doctor</td><td><%= esc(doctor.get("name").getAsString()) %></td></tr>
    <tr><td>Room</td><td><%= esc(doctor.has("room") && !doctor.get("room").isJsonNull()
                            ? doctor.get("room").getAsString() : "") %></td></tr>
    <tr><td>Date</td><td><%= esc(slot.get("slot_date").getAsString()) %></td></tr>
    <tr><td>Start time</td><td><%= esc(slot.get("start_time").getAsString()) %></td></tr>
    <tr><td>Total to pay</td>
        <td class="money"><strong><%= String.format(java.util.Locale.US, "%.2f EGP",
                invoice.get("total").getAsDouble()) %></strong></td></tr>
    <tr><td>Insurance covered</td>
        <td class="money"><%= String.format(java.util.Locale.US, "%.2f EGP",
                invoice.get("insurance_covered").getAsDouble()) %></td></tr>
    <tr><td>Booking fee</td>
        <td class="money"><%= String.format(java.util.Locale.US, "%.2f EGP",
                invoice.get("booking_fee").getAsDouble()) %></td></tr>
</table>

<% if ("SENT".equals(notification)) { %>
<p class="ok">A confirmation was sent to you by EMAIL and SMS.</p>
<% } else { %>
<p class="error">The confirmation message could not be sent, but your booking is safe.</p>
<% } %>

<p><a href="index">Back to the doctors</a></p>

</body>
</html>
