<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="medibook.Config, com.google.gson.JsonArray, com.google.gson.JsonElement, com.google.gson.JsonObject, java.util.Map" %>
<%@ include file="/WEB-INF/esc.jspf" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect("login");
        return;
    }
    JsonObject doctor = (JsonObject) request.getAttribute("doctor");
    if (doctor == null) {
        response.sendRedirect("index");
        return;
    }
    Map<String, JsonArray> slotsByDate =
            (Map<String, JsonArray>) request.getAttribute("slotsByDate");
    if (slotsByDate == null) {
        slotsByDate = new java.util.LinkedHashMap<String, JsonArray>();
    }
    String selectedDate = (String) request.getAttribute("selectedDate");
    if (selectedDate == null) {
        selectedDate = "";
    }
    int doctorId = doctor.get("doctor_id").getAsInt();
    double fee = doctor.get("consultation_fee").getAsDouble();
%>
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title><%= esc(Config.clinicName()) %> - Free slots</title>
<link rel="stylesheet" href="style.css">
</head>
<body>

<div class="nav">
    <strong><%= esc(Config.clinicName()) %></strong>
    <a href="index">Doctors</a>
    <a href="status">System status</a>
    <a href="logout">Log out</a>
</div>

<h1>Free slots of <%= esc(doctor.get("name").getAsString()) %></h1>
<p>
    <%= esc(doctor.get("specialty").getAsString()) %>
    - consultation <%= String.format(java.util.Locale.US, "%.2f EGP", fee) %>
    - room <%= esc(doctor.has("room") && !doctor.get("room").isJsonNull()
                    ? doctor.get("room").getAsString() : "") %>
</p>
<p><a href="index">Back to the doctors</a></p>

<form method="get" action="slots">
    <input type="hidden" name="doctor_id" value="<%= doctorId %>">
    <label>Show one date
        <input type="date" name="date" value="<%= esc(selectedDate) %>">
    </label>
    <button type="submit">Show</button>
    <% if (!selectedDate.isEmpty()) { %>
    <a href="slots?doctor_id=<%= doctorId %>">Show all dates</a>
    <% } %>
</form>

<% if (slotsByDate.isEmpty()) { %>
<p>No free slot for this doctor.</p>
<% } else {
       for (Map.Entry<String, JsonArray> group : slotsByDate.entrySet()) { %>
<h2><%= esc(group.getKey()) %></h2>
<table>
    <tr>
        <th>Start time</th>
        <th>Status</th>
        <th></th>
    </tr>
    <% for (JsonElement element : group.getValue()) {
           JsonObject slot = element.getAsJsonObject(); %>
    <tr>
        <td><%= esc(slot.get("start_time").getAsString()) %></td>
        <td><%= esc(slot.get("status").getAsString()) %></td>
        <td><% if ("AVAILABLE".equals(slot.get("status").getAsString())) { %>
            <a href="quote?doctor_id=<%= doctorId %>&amp;slot_id=<%= slot.get("slot_id").getAsInt() %>">Book</a>
            <% } %></td>
    </tr>
    <% } %>
</table>
<%     }
   } %>

</body>
</html>
