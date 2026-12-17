<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="medibook.Config, com.google.gson.JsonArray, com.google.gson.JsonElement, com.google.gson.JsonObject" %>
<%@ include file="/WEB-INF/esc.jspf" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect("login");
        return;
    }
    JsonArray doctors = (JsonArray) request.getAttribute("doctors");
    if (doctors == null) {
        // opened directly - let DoctorDashboardServlet load the doctors
        request.getRequestDispatcher("/doctor-dashboard").forward(request, response);
        return;
    }
    String selectedDoctorId = (String) request.getAttribute("selectedDoctorId");
    if (selectedDoctorId == null) {
        selectedDoctorId = "1";
    }
    String selectedDate = (String) request.getAttribute("selectedDate");
    if (selectedDate == null) {
        selectedDate = "";
    }
    JsonArray appointments = (JsonArray) request.getAttribute("appointments");
    Object patientName = session.getAttribute("patient_name");
%>
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title><%= esc(Config.clinicName()) %> - Doctor dashboard</title>
<link rel="stylesheet" href="style.css">
</head>
<body>

<div class="nav">
    <strong><%= esc(Config.clinicName()) %></strong>
    <a href="index">Doctors</a>
    <a href="my-appointments">My appointments</a>
    <a href="doctor-dashboard">Doctor dashboard</a>
    <a href="status">System status</a>
    Logged in as <%= esc(patientName == null ? "" : patientName.toString()) %>
    <a href="logout">Log out</a>
</div>

<h1>Doctor dashboard</h1>

<form method="get" action="doctor-dashboard">
    <label>Doctor
        <select name="doctor_id">
            <% for (JsonElement element : doctors) {
                   JsonObject doctor = element.getAsJsonObject();
                   int id = doctor.get("doctor_id").getAsInt(); %>
            <option value="<%= id %>" <%= String.valueOf(id).equals(selectedDoctorId) ? "selected" : "" %>>
                <%= esc(doctor.get("name").getAsString()) %>
            </option>
            <% } %>
        </select>
    </label>
    <label>Date
        <input type="date" name="date" value="<%= esc(selectedDate) %>">
    </label>
    <button type="submit">Show appointments</button>
</form>

<% if (appointments == null) { %>
<p class="muted">Pick a doctor and a date to see that day's appointments.</p>
<% } else if (appointments.size() == 0) { %>
<p>No appointment for this doctor on <%= esc(selectedDate.isEmpty() ? "this date" : selectedDate) %>.</p>
<% } else { %>
<table>
    <tr>
        <th>Time</th>
        <th>#</th>
        <th>Patient</th>
        <th>Reason</th>
        <th>Status</th>
        <th></th>
    </tr>
    <% for (JsonElement element : appointments) {
           JsonObject appointment = element.getAsJsonObject();
           String status = appointment.get("status").getAsString();
           int id = appointment.get("appointment_id").getAsInt(); %>
    <tr>
        <td><%= esc(appointment.has("start_time")
                    && !appointment.get("start_time").isJsonNull()
                    ? appointment.get("start_time").getAsString() : "") %></td>
        <td><%= id %></td>
        <td><%= esc(appointment.has("patient_name")
                    && !appointment.get("patient_name").isJsonNull()
                    ? appointment.get("patient_name").getAsString() : "-") %></td>
        <td><%= esc(appointment.has("reason")
                    && !appointment.get("reason").isJsonNull()
                    ? appointment.get("reason").getAsString() : "") %></td>
        <td><%= esc(status) %></td>
        <td>
            <% if ("CONFIRMED".equals(status)) { %>
            <form method="post" action="doctor-dashboard" style="display:inline">
                <input type="hidden" name="appointment_id" value="<%= id %>">
                <input type="hidden" name="doctor_id" value="<%= esc(selectedDoctorId) %>">
                <input type="hidden" name="date" value="<%= esc(selectedDate) %>">
                <button type="submit">Mark completed</button>
            </form>
            <% } %>
        </td>
    </tr>
    <% } %>
</table>
<% } %>

<p><a href="index">Back to the doctors</a></p>

</body>
</html>
