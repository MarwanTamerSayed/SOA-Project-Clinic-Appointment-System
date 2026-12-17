package medibook;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import com.google.gson.JsonArray;
import com.google.gson.JsonParser;

/**
 * doctor.jsp (F1) - the appointments of one doctor on one date, with the
 * patients' names, and the "Mark completed" button.
 *   GET  calls the Appointment Service:
 *        GET /api/appointments?doctor_id=1&date=2026-12-27
 *   POST calls PUT /api/appointments/{id}/complete (section 6.3), then
 *        comes back to the same day.
 */
@WebServlet(name = "DoctorDashboardServlet",
            urlPatterns = {"/doctor-dashboard"})
public class DoctorDashboardServlet extends HttpServlet 
{

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
    {
        if (!loggedIn(request, response)) 
        {
            return;
        }

        // the doctor list, for the picker
        ApiClient.Reply doctorsReply = ApiClient.get(Config.doctorUrl("/api/doctors"));
        if (doctorsReply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (doctorsReply.status != 200) 
        {
            Web.showError(request, response, doctorsReply.status,
                    Web.serviceMessage(doctorsReply.body));
            return;
        }
        JsonArray doctors = JsonParser.parseString(doctorsReply.body).getAsJsonArray();

        String doctorId = request.getParameter("doctor_id");
        String date = request.getParameter("date");

        // the first visit only shows the form
        if (date == null || date.trim().isEmpty()) 
        {
            request.setAttribute("doctors", doctors);
            request.setAttribute("selectedDoctorId",
                    doctorId == null || !doctorId.matches("\\d+") ? "1" : doctorId);
            request.setAttribute("selectedDate", "");
            request.setAttribute("appointments", null);
            request.getRequestDispatcher("/doctor.jsp").forward(request, response);
            return;
        }

        if (doctorId == null || !doctorId.matches("\\d+")) 
        {
            Web.showError(request, response, 400, "Please choose a doctor first");
            return;
        }

        String path = "/api/appointments?doctor_id="
                + URLEncoder.encode(doctorId, StandardCharsets.UTF_8)
                + "&date=" + URLEncoder.encode(date.trim(), StandardCharsets.UTF_8);
        ApiClient.Reply reply = ApiClient.get(Config.appointmentUrl(path));

        if (reply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (reply.status != 200) 
        {
            Web.showError(request, response, reply.status, Web.serviceMessage(reply.body));
            return;
        }
        JsonArray appointments = JsonParser.parseString(reply.body).getAsJsonArray();

        request.setAttribute("doctors", doctors);
        request.setAttribute("selectedDoctorId", doctorId);
        request.setAttribute("selectedDate", date.trim());
        request.setAttribute("appointments", appointments);
        request.getRequestDispatcher("/doctor.jsp").forward(request, response);
    }

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
    {
        if (!loggedIn(request, response)) 
        {
            return;
        }

        String appointmentId = request.getParameter("appointment_id");
        String doctorId = request.getParameter("doctor_id");
        String date = request.getParameter("date");
        if (appointmentId == null || !appointmentId.matches("\\d+")) 
        {
            Web.showError(request, response, 400, "Please choose an appointment first");
            return;
        }

        ApiClient.Reply reply = ApiClient.put(
                Config.appointmentUrl("/api/appointments/" + appointmentId + "/complete"),
                null);

        if (reply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (reply.status != 200) 
        {
            Web.showError(request, response, reply.status, Web.serviceMessage(reply.body));
            return;
        }

        // back to the same doctor and date
        StringBuilder target = new StringBuilder("doctor-dashboard");
        if (doctorId != null && doctorId.matches("\\d+")) 
        {
            target.append("?doctor_id=").append(doctorId);
            if (date != null && !date.trim().isEmpty()) 
            {
                target.append("&date=")
                        .append(URLEncoder.encode(date.trim(), StandardCharsets.UTF_8));
            }
        }
        response.sendRedirect(target.toString());
    }

    private boolean loggedIn(HttpServletRequest request, HttpServletResponse response)
            throws IOException 
    {
        HttpSession session = request.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) 
        {
            response.sendRedirect("login");
            return false;
        }
        return true;
    }
}
