<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="java.util.List, medibook.Config, medibook.HealthServlet.ServiceStatus" %>
<%@ include file="/WEB-INF/esc.jspf" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect("login");
        return;
    }
    @SuppressWarnings("unchecked")
    List<ServiceStatus> statuses = (List<ServiceStatus>) request.getAttribute("statuses");
    if (statuses == null) {
        // Opened directly: let HealthServlet check the services first.
        request.getRequestDispatcher("/status").forward(request, response);
        return;
    }
    int upCount = 0;
    for (ServiceStatus s : statuses) {
        if (s.up) {
            upCount++;
        }
    }
%>
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title><%= esc(Config.clinicName()) %> - System status</title>
<link rel="stylesheet" href="style.css">
</head>
<body>

<div class="nav">
    <strong><%= esc(Config.clinicName()) %></strong>
    <a href="index">Doctors</a>
    <a href="status">System status</a>
    <a href="logout">Log out</a>
</div>

<h1>System status</h1>
<p class="muted"><%= upCount %> of <%= statuses.size() %> services are running.</p>

<table>
    <tr>
        <th>Service</th>
        <th>Port</th>
        <th>Status</th>
    </tr>
    <% for (ServiceStatus s : statuses) { %>
    <tr>
        <td><%= esc(s.name) %></td>
        <td><%= esc(s.port) %></td>
        <td class="<%= s.up ? "ok" : "error" %>"><%= s.up ? "UP" : "DOWN" %></td>
    </tr>
    <% } %>
</table>

<p><a href="status">Refresh</a></p>

</body>
</html>
