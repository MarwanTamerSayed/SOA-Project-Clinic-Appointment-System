<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="medibook.Config, com.google.gson.JsonArray, com.google.gson.JsonElement, com.google.gson.JsonObject" %>
<%@ include file="/WEB-INF/esc.jspf" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect("login");
        return;
    }
    JsonArray appointments = (JsonArray) request.getAttribute("appointments");
    if (appointments == null) {
        // opened directly - let MyAppointmentsServlet load them
        request.getRequestDispatcher("/my-appointments").forward(request, response);
        return;
    }
    Object patientName = session.getAttribute("patient_name");
%>
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title><%= esc(Config.clinicName()) %> - My appointments</title>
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

<h1>My appointments</h1>

<% if (appointments.size() == 0) { %>
<p>You have no appointments yet. <a href="index">Book one</a>.</p>
<% } else { %>
<table>
    <tr>
        <th>#</th>
        <th>Doctor</th>
        <th>Date</th>
        <th>Time</th>
        <th>Reason</th>
        <th>Status</th>
        <th></th>
    </tr>
    <% for (JsonElement element : appointments) {
           JsonObject appointment = element.getAsJsonObject();
           String status = appointment.get("status").getAsString();
           int id = appointment.get("appointment_id").getAsInt(); %>
    <tr>
        <td><%= id %></td>
        <td><%= esc(appointment.has("doctor_name")
                    ? appointment.get("doctor_name").getAsString() : "") %></td>
        <td><%= esc(appointment.has("slot_date")
                    && !appointment.get("slot_date").isJsonNull()
                    ? appointment.get("slot_date").getAsString() : "-") %></td>
        <td><%= esc(appointment.has("start_time")
                    && !appointment.get("start_time").isJsonNull()
                    ? appointment.get("start_time").getAsString() : "-") %></td>
        <td><%= esc(appointment.has("reason")
                    && !appointment.get("reason").isJsonNull()
                    ? appointment.get("reason").getAsString() : "") %></td>
        <td><%= esc(status) %></td>
        <td>
            <% if ("CONFIRMED".equals(status)) { %>
            <form method="post" action="cancel" style="display:inline">
                <input type="hidden" name="appointment_id" value="<%= id %>">
                <button type="submit">Cancel</button>
            </form>
            <a href="reschedule?appointment_id=<%= id %>">Reschedule</a>
            <% } %>
        </td>
    </tr>
    <% } %>
</table>
<% } %>

<p><a href="index">Back to the doctors</a></p>

</body>
</html>
