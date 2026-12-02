<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="medibook.Config" %>
<%@ include file="/WEB-INF/esc.jspf" %>
<%
    if (session.getAttribute("patient_id") != null) {
        response.sendRedirect("index");
        return;
    }
    String registered = request.getParameter("registered");
%>
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title><%= esc(Config.clinicName()) %> - Log in</title>
<link rel="stylesheet" href="style.css">
</head>
<body>

<h1>Log in</h1>
<p class="muted"><%= esc(Config.clinicName()) %></p>

<% if ("1".equals(registered)) { %>
<p class="ok">Registration successful. Please log in.</p>
<% } %>

<form method="post" action="login">
    <label>Email
        <input type="email" name="email" required>
    </label>
    <label>Password
        <input type="password" name="password" required>
    </label>
    <button type="submit">Log in</button>
</form>

<p><a href="register">No account yet - Register</a></p>

</body>
</html>
