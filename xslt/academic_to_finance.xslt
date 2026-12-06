<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:a="http://ptit.edu.vn/academic" xmlns:f="http://ptit.edu.vn/finance" exclude-result-prefixes="a">
<xsl:output method="xml" encoding="UTF-8" indent="yes"/>
<xsl:template match="/">
<f:FinanceInvoice>
<xsl:attribute name="invoiceId">INV-<xsl:value-of select="a:AcademicRegistration/@registrationId"/></xsl:attribute>
<xsl:attribute name="sourceRegistrationId"><xsl:value-of select="a:AcademicRegistration/@registrationId"/></xsl:attribute>
<xsl:attribute name="generatedAt"><xsl:value-of select="a:AcademicRegistration/@createdAt"/></xsl:attribute>
<f:Customer><f:CustomerId><xsl:value-of select="a:AcademicRegistration/a:Student/a:StudentId"/></f:CustomerId><f:CustomerName><xsl:value-of select="a:AcademicRegistration/a:Student/a:FullName"/></f:CustomerName><f:Email><xsl:value-of select="a:AcademicRegistration/a:Student/a:Email"/></f:Email></f:Customer>
<f:Semester><xsl:value-of select="a:AcademicRegistration/a:Semester/a:SemesterName"/></f:Semester>
<f:InvoiceDetails><xsl:for-each select="a:AcademicRegistration/a:Courses/a:Course"><f:Item>
<f:CourseCode><xsl:value-of select="a:CourseId"/></f:CourseCode><f:Description><xsl:value-of select="a:CourseName"/></f:Description>
<f:Credits><xsl:value-of select="a:Credits"/></f:Credits><f:UnitPrice><xsl:value-of select="a:TuitionPerCredit"/></f:UnitPrice>
<f:Amount><xsl:value-of select="number(a:Credits) * number(a:TuitionPerCredit)"/></f:Amount>
</f:Item></xsl:for-each></f:InvoiceDetails>
<f:TotalCredits><xsl:value-of select="sum(a:AcademicRegistration/a:Courses/a:Course/a:Credits)"/></f:TotalCredits>
<f:TotalAmount><xsl:value-of select="sum(a:AcademicRegistration/a:Courses/a:Course/a:Credits) * number(a:AcademicRegistration/a:Courses/a:Course[1]/a:TuitionPerCredit)"/></f:TotalAmount><f:Status>UNPAID</f:Status>
</f:FinanceInvoice></xsl:template></xsl:stylesheet>