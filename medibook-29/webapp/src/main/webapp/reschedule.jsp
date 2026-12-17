<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="medibook.Config, com.google.gson.JsonArray, com.google.gson.JsonElement, com.google.gson.JsonObject" %>
<%@ include file="/WEB-INF/esc.jspf" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect("login");
        return;
    }
    JsonObject appointment = (JsonObject) request.getAttribute("appointment");
    if (appointment == null) {
        response.sendRedirect("my-appointments");
        return;
    }
    JsonObject doctor = (JsonObject) request.getAttribute("doctor");
    JsonObject currentSlot = (JsonObject) request.getAttribute("currentSlot");
    JsonArray slots = (JsonArray) request.getAttribute("slots");
    if (slots == null) {
        slots = new com.google.gson.JsonArray();
    }
    String selectedDate = (String) request.getAttribute("selectedDate");
    if (selectedDate == null) {
        selectedDate = "";
    }
    int appointmentId = appointment.get("appointment_id").getAsInt();
%>
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title><%= esc(Config.clinicName()) %> - Reschedule</title>
<link rel="stylesheet" href="style.css">
</head>
<body>

<div class="nav">
    <strong><%= esc(Config.clinicName()) %></strong>
    <a href="index">Doctors</a>
    <a href="my-appointments">My appointments</a>
    <a href="doctor-dashboard">Doctor dashboard</a>
    <a href="status">System status</a>
    <a href="logout">Log out</a>
</div>

<h1>Reschedule appointment #<%= appointmentId %></h1>

<p>
    <%= esc(doctor.get("name").getAsString()) %>
    - currently <%= esc(currentSlot.get("slot_date").getAsString()) %>
    at <%= esc(currentSlot.get("start_time").getAsString()) %>
    - status <%= esc(appointment.get("status").getAsString()) %>
</p>
<p class="muted">The doctor and the price do not change, only the time.</p>

<form method="get" action="reschedule">
    <input type="hidden" name="appointment_id" value="<%= appointmentId %>">
    <label>New date
        <input type="date" name="date" value="<%= esc(selectedDate) %>">
    </label>
    <button type="submit">Show free slots</button>
</form>

<% if (slots.size() == 0) { %>
<p>No free slot for this doctor<%= selectedDate.isEmpty() ? "" : " on " + esc(selectedDate) %>.</p>
<% } else { %>
<form method="post" action="reschedule">
    <input type="hidden" name="appointment_id" value="<%= appointmentId %>">
    <table>
        <tr>
            <th></th>
            <th>Date</th>
            <th>Start time</th>
        </tr>
        <% for (JsonElement element : slots) {
               JsonObject slot = element.getAsJsonObject(); %>
        <tr>
            <td><input type="radio" name="new_slot_id"
                       value="<%= slot.get("slot_id").getAsInt() %>" required></td>
            <td><%= esc(slot.get("slot_date").getAsString()) %></td>
            <td><%= esc(slot.get("start_time").getAsString()) %></td>
        </tr>
        <% } %>
    </table>
    <button type="submit">Move appointment</button>
</form>
<% } %>

<p><a href="my-appointments">Back to my appointments</a></p>

</body>
</html>
