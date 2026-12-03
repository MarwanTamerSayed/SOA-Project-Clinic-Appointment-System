<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="medibook.Config" %>
<%@ include file="/WEB-INF/esc.jspf" %>
<%
    Object statusAttribute = request.getAttribute("status");
    Object messageAttribute = request.getAttribute("message");
    String statusText = statusAttribute == null ? "" : statusAttribute.toString();
    String messageText = messageAttribute == null
            ? "Something went wrong. Please try again."
            : messageAttribute.toString();
%>
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title><%= esc(Config.clinicName()) %> - Error</title>
<link rel="stylesheet" href="style.css">
</head>
<body>

<div class="nav">
    <strong><%= esc(Config.clinicName()) %></strong>
    <a href="index">Doctors</a>
    <a href="login">Log in</a>
</div>

<h1>Sorry, something went wrong</h1>
<% if (!statusText.isEmpty()) { %>
<p class="muted">Error <%= esc(statusText) %></p>
<% } %>
<p class="error"><%= esc(messageText) %></p>

<p><a href="index">Back to the doctors</a></p>

</body>
</html>
