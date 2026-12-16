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
        // The page was opened directly (for example as the welcome file):
        // let DoctorServlet load the doctors.
        request.getRequestDispatcher("/index").forward(request, response);
        return;
    }
    String selectedSpecialty = (String) request.getAttribute("selectedSpecialty");
    if (selectedSpecialty == null) {
        selectedSpecialty = "";
    }
    Object patientName = session.getAttribute("patient_name");
%>
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title><%= esc(Config.clinicName()) %> - Doctors</title>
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

<h1>Our doctors</h1>

<form method="get" action="doctors">
    <label>Specialty
        <select name="specialty">
            <option value="" <%= selectedSpecialty.isEmpty() ? "selected" : "" %>>All specialties</option>
            <option value="Cardiology" <%= selectedSpecialty.equals("Cardiology") ? "selected" : "" %>>Cardiology</option>
            <option value="ENT" <%= selectedSpecialty.equals("ENT") ? "selected" : "" %>>ENT</option>
            <option value="Dermatology" <%= selectedSpecialty.equals("Dermatology") ? "selected" : "" %>>Dermatology</option>
            <option value="Pediatrics" <%= selectedSpecialty.equals("Pediatrics") ? "selected" : "" %>>Pediatrics</option>
            <option value="Dentistry" <%= selectedSpecialty.equals("Dentistry") ? "selected" : "" %>>Dentistry</option>
        </select>
    </label>
    <button type="submit">Filter</button>
</form>

<% if (doctors.size() == 0) { %>
<p>No doctor matches this filter.</p>
<% } else { %>
<table>
    <tr>
        <th>Name</th>
        <th>Specialty</th>
        <th>Consultation fee</th>
        <th>Room</th>
        <th></th>
    </tr>
    <% for (JsonElement element : doctors) {
           JsonObject doctor = element.getAsJsonObject();
           double fee = doctor.get("consultation_fee").getAsDouble(); %>
    <tr>
        <td><%= esc(doctor.get("name").getAsString()) %></td>
        <td><%= esc(doctor.get("specialty").getAsString()) %></td>
        <td class="money"><%= String.format(java.util.Locale.US, "%.2f EGP", fee) %></td>
        <td><%= esc(doctor.has("room") && !doctor.get("room").isJsonNull()
                    ? doctor.get("room").getAsString() : "") %></td>
        <td><a href="slots?doctor_id=<%= doctor.get("doctor_id").getAsInt() %>">View slots</a></td>
    </tr>
    <% } %>
</table>
<% } %>

</body>
</html>
