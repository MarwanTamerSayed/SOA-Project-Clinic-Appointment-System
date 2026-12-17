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
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * reschedule.jsp (F2) - move a CONFIRMED appointment to another free
 * slot of the SAME doctor.
 *   GET  shows the appointment, its current slot and the free slots of
 *        that doctor on a date
 *   POST calls the Appointment Service:
 *        PUT /api/appointments/{id}/reschedule  {"new_slot_id": ...}
 * The invoice does not change: the doctor and the fee stay the same.
 */
@WebServlet(name = "RescheduleServlet", urlPatterns = {"/reschedule"})
public class RescheduleServlet extends HttpServlet 
{

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
    {
        if (!loggedIn(request, response)) 
        {
            return;
        }

        String appointmentId = request.getParameter("appointment_id");
        if (appointmentId == null || !appointmentId.matches("\\d+")) 
        {
            Web.showError(request, response, 400, "Please choose an appointment first");
            return;
        }

        // the appointment itself
        ApiClient.Reply reply = ApiClient.get(
                Config.appointmentUrl("/api/appointments/" + appointmentId));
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
        JsonObject appointment = JsonParser.parseString(reply.body).getAsJsonObject();
        if (!"CONFIRMED".equals(appointment.get("status").getAsString())) 
        {
            Web.showError(request, response, 409,
                    "Only a confirmed appointment can be rescheduled");
            return;
        }

        int doctorId = appointment.get("doctor_id").getAsInt();
        int slotId = appointment.get("slot_id").getAsInt();

        // the doctor, for the name on the page
        ApiClient.Reply doctorReply = ApiClient.get(
                Config.doctorUrl("/api/doctors/" + doctorId));
        if (doctorReply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (doctorReply.status != 200) 
        {
            Web.showError(request, response, doctorReply.status,
                    Web.serviceMessage(doctorReply.body));
            return;
        }
        JsonObject doctor = JsonParser.parseString(doctorReply.body).getAsJsonObject();

        // the current slot, for the date the picker starts on
        ApiClient.Reply slotReply = ApiClient.get(
                Config.doctorUrl("/api/slots/" + slotId));
        if (slotReply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (slotReply.status != 200) 
        {
            Web.showError(request, response, slotReply.status,
                    Web.serviceMessage(slotReply.body));
            return;
        }
        JsonObject currentSlot = JsonParser.parseString(slotReply.body).getAsJsonObject();

        // the free slots of that doctor on the chosen date (all dates if none)
        String date = request.getParameter("date");
        String path = "/api/doctors/" + doctorId + "/slots";
        if (date != null && !date.trim().isEmpty()) 
        {
            path = path + "?date="
                    + URLEncoder.encode(date.trim(), StandardCharsets.UTF_8);
        }
        ApiClient.Reply slotsReply = ApiClient.get(Config.doctorUrl(path));
        if (slotsReply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (slotsReply.status != 200) 
        {
            Web.showError(request, response, slotsReply.status,
                    Web.serviceMessage(slotsReply.body));
            return;
        }
        JsonArray slots = JsonParser.parseString(slotsReply.body).getAsJsonArray();

        request.setAttribute("appointment", appointment);
        request.setAttribute("doctor", doctor);
        request.setAttribute("currentSlot", currentSlot);
        request.setAttribute("slots", slots);
        // empty date = every free slot of that doctor; the form filters
        // once the patient picks a date
        request.setAttribute("selectedDate", date == null ? "" : date.trim());
        request.getRequestDispatcher("/reschedule.jsp").forward(request, response);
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
        String newSlotId = request.getParameter("new_slot_id");
        if (appointmentId == null || !appointmentId.matches("\\d+")
                || newSlotId == null || !newSlotId.matches("\\d+")) 
        {
            Web.showError(request, response, 400, "Please choose a new slot first");
            return;
        }

        // Gson builds the JSON (never String concatenation)
        JsonObject body = new JsonObject();
        body.addProperty("new_slot_id", Integer.parseInt(newSlotId));

        ApiClient.Reply reply = ApiClient.put(
                Config.appointmentUrl("/api/appointments/" + appointmentId + "/reschedule"),
                body.toString());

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

        response.sendRedirect("my-appointments");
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
